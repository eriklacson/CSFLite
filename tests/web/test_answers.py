"""Saving answers and notes on the section screens (plan T-44, T-46; INV-1, INV-4, INV-17, INV-19, INV-33; F-6;
standards §4).

Field names: the answer to a question is posted under its subcategory ID, such as `GV.OC-01`. Its notes are
posted under `notes-` and the ID, such as `notes-GV.OC-01`.

Each test imports the code under test inside the test, so the file is collected before it exists.
No-session tests send their requests as HTTPS, so the public-mode redirect does not hide the login check.
"""

import logging
import re
import secrets
import uuid

import pytest
from django.test import Client

pytestmark = pytest.mark.django_db

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
BLANK_ERROR = "Answer this question."
WRONG_ERROR = "Choose Yes, Partial or No."


def _models():
    from csflite.assessments.models import Assessment, Response

    return Assessment, Response


def _sections():
    """The lookup's subcategory IDs grouped by CSF Function, in file order."""
    from csflite.assessments.lookup import get_lookup

    groups = []
    for row in get_lookup().rows:
        if not groups or groups[-1][0] != row["csf_function"]:
            groups.append((row["csf_function"], []))
        groups[-1][1].append(row["csf_subcategory_id"])
    return [ids for _, ids in groups]


def _create(label="Example Org", status="draft"):
    Assessment, _ = _models()
    return Assessment.objects.create(label=label, status=status)


def _url(a, n):
    return f"/assessments/{a.id}/section/{n}"


def _answers(ids, value="Yes", **notes):
    data = {sid: value for sid in ids}
    for sid, text in notes.items():
        data[f"notes-{sid}"] = text
    return data


def _saved(a):
    _, Response = _models()
    return {r.csf_subcategory_id: r.response for r in Response.objects.filter(assessment=a)}


def _checked(body, sid):
    """The value of the checked radio for `sid`, or None."""
    for tag in re.findall(r"<input[^>]*>", body):
        if f'name="{sid}"' in tag and re.search(r"\bchecked\b", tag):
            return re.search(r'value="([^"]*)"', tag).group(1)
    return None


# --- the form ------------------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_section_is_a_post_form_with_a_csrf_token(client):
    a = _create()
    body = client.get(_url(a, 1)).content.decode()

    assert re.search(r'<form[^>]*method="post"', body)
    assert 'name="csrfmiddlewaretoken"' in body
    for sid in _sections()[0]:
        for value in ("Yes", "Partial", "No"):
            assert re.search(rf'<input[^>]*name="{re.escape(sid)}"[^>]*value="{value}"', body), (sid, value)
        assert f'name="notes-{sid}"' in body


@pytest.mark.usefixtures("local_mode")
def test_the_form_says_nothing_about_unsaved_answers(client):
    """MOCK_FORMS is gone (T-46)."""
    body = client.get(_url(_create(), 1)).content.decode()

    assert "answers are not saved" not in body
    assert "Prototype content" not in body


@pytest.mark.usefixtures("local_mode")
def test_a_new_section_has_nothing_checked(client):
    """INV-1: nothing is defaulted."""
    body = client.get(_url(_create(), 1)).content.decode()

    for sid in _sections()[0]:
        assert _checked(body, sid) is None


# --- saving --------------------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_next_saves_the_exact_answers_and_opens_the_next_section(client):
    a = _create()
    ids = _sections()[0]
    values = ["Yes", "Partial", "No"]
    data = {sid: values[i % 3] for i, sid in enumerate(ids)}

    r = client.post(_url(a, 1), data)

    assert r.status_code == 302
    assert r["Location"] == _url(a, 2)
    assert _saved(a) == data


@pytest.mark.usefixtures("local_mode")
def test_next_on_the_last_section_opens_the_results(client):
    a = _create()
    n = len(_sections())

    r = client.post(_url(a, n), _answers(_sections()[-1]))

    assert r.status_code == 302
    assert r["Location"] == f"/assessments/{a.id}/results"


@pytest.mark.usefixtures("local_mode")
def test_notes_are_saved(client):
    a = _create()
    ids = _sections()[0]
    client.post(_url(a, 1), _answers(ids, **{ids[0]: "Policy signed in March.\nReview due."}))

    _, Response = _models()
    assert Response.objects.get(assessment=a, csf_subcategory_id=ids[0]).notes == "Policy signed in March.\nReview due."
    assert Response.objects.get(assessment=a, csf_subcategory_id=ids[1]).notes == ""


@pytest.mark.usefixtures("local_mode")
def test_saved_answers_and_notes_are_shown_again(client):
    a = _create()
    ids = _sections()[0]
    data = _answers(ids, "Partial", **{ids[0]: "Kept note"})
    client.post(_url(a, 1), data)

    body = client.get(_url(a, 1)).content.decode()

    for sid in ids:
        assert _checked(body, sid) == "Partial"
    assert "Kept note" in body


@pytest.mark.usefixtures("local_mode")
def test_saving_again_changes_the_answer_without_a_second_row(client):
    a = _create()
    ids = _sections()[0]
    client.post(_url(a, 1), _answers(ids, "Yes"))
    client.post(_url(a, 1), _answers(ids, "No"))

    _, Response = _models()
    assert Response.objects.filter(assessment=a).count() == len(ids)
    assert set(_saved(a).values()) == {"No"}


@pytest.mark.usefixtures("local_mode")
def test_answers_belong_to_their_own_assessment(client):
    a = _create("A")
    b = _create("B")
    ids = _sections()[0]
    client.post(_url(a, 1), _answers(ids, "Yes"))

    assert _saved(b) == {}


# --- blanks and wrong values (INV-1, F-6) --------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_a_blank_answer_blocks_next_and_keeps_the_other_answers(client):
    a = _create()
    ids = _sections()[0]
    data = _answers(ids[1:], "Partial", **{ids[1]: "Note to keep"})

    r = client.post(_url(a, 1), data)
    body = r.content.decode()

    assert r.status_code == 200
    assert BLANK_ERROR in body
    assert _checked(body, ids[0]) is None
    for sid in ids[1:]:
        assert _checked(body, sid) == "Partial"
    assert "Note to keep" in body
    assert _saved(a) == {}


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("value", ["yes", "YES", "Maybe", "N/A", ""])
def test_a_wrong_value_blocks_next(client, value):
    """INV-1: exact, case-sensitive, no synonyms."""
    a = _create()
    ids = _sections()[0]
    data = _answers(ids)
    data[ids[0]] = value

    r = client.post(_url(a, 1), data)

    assert r.status_code == 200
    assert (BLANK_ERROR if value == "" else WRONG_ERROR) in r.content.decode()
    assert _saved(a) == {}


@pytest.mark.usefixtures("local_mode")
def test_a_blocked_section_leaves_the_status_alone(client):
    a = _create()
    client.post(_url(a, 1), {})

    a.refresh_from_db()
    assert a.status == "draft"


@pytest.mark.usefixtures("local_mode")
def test_answers_for_another_section_or_an_unknown_id_are_not_saved(client):
    """INV-4: only the section's own lookup IDs are read."""
    a = _create()
    data = _answers(_sections()[0])
    data[_sections()[1][0]] = "Yes"
    data["XX.XX-99"] = "Yes"

    client.post(_url(a, 1), data)

    assert set(_saved(a)) == set(_sections()[0])


@pytest.mark.usefixtures("local_mode")
def test_posting_to_an_unknown_assessment_or_section_is_a_404(client):
    a = _create()
    ids = _sections()[0]

    assert client.post(f"/assessments/{uuid.uuid4()}/section/1", _answers(ids)).status_code == 404
    assert client.post(_url(a, len(_sections()) + 1), _answers(ids)).status_code == 404
    assert _saved(a) == {}


# --- status (INV-33) -----------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_the_first_saved_answer_sets_in_progress(client):
    a = _create()
    client.post(_url(a, 1), _answers(_sections()[0]))

    a.refresh_from_db()
    assert a.status == "in_progress"


@pytest.mark.usefixtures("local_mode")
def test_a_saved_change_reopens_a_completed_assessment(client):
    a = _create(status="completed")
    client.post(_url(a, 1), _answers(_sections()[0]))

    a.refresh_from_db()
    assert a.status == "in_progress"


# --- progress ------------------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_progress_is_shown_on_the_section_and_the_list(client):
    a = _create()
    first = _sections()[0]
    total = sum(len(ids) for ids in _sections())

    assert f"0 of {total} answered" in client.get(_url(a, 1)).content.decode()
    client.post(_url(a, 1), _answers(first))

    assert f"{len(first)} of {total} answered" in client.get(_url(a, 2)).content.decode()
    assert f"{len(first)} of {total} answered" in client.get("/").content.decode()


# --- CSRF and public mode (INV-19, INV-17) -------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_section_post_needs_a_csrf_token():
    """INV-19."""
    a = _create()
    r = Client(enforce_csrf_checks=True).post(_url(a, 1), _answers(_sections()[0]))

    assert r.status_code == 403
    assert _saved(a) == {}


@pytest.mark.usefixtures("public_mode")
def test_section_post_with_no_session_saves_nothing():
    """INV-17, with CSFLITE_PUBLIC=true (the `public_mode` fixture)."""
    a = _create()
    r = Client(**HTTPS).post(_url(a, 1), _answers(_sections()[0]))

    assert r.status_code == 302
    assert r["Location"] == "/login"
    assert _saved(a) == {}


@pytest.mark.usefixtures("public_mode")
def test_section_post_works_after_sign_in(password):
    a = _create()
    c = Client(**HTTPS)
    c.post("/login", {"password": password})

    r = c.post(_url(a, 1), _answers(_sections()[0]))

    assert r.status_code == 302
    assert set(_saved(a)) == set(_sections()[0])


# --- logs (standards §4) -------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_notes_and_response_values_never_reach_the_logs(client, caplog):
    """Canary notes, and the submitted values, appear in no log record."""
    canary = f"canary-{secrets.token_hex(8)}@test"
    caplog.set_level(logging.DEBUG)
    a = _create()
    sections = _sections()

    for n, ids in enumerate(sections, start=1):
        client.post(_url(a, n), _answers(ids, "Partial", **{sid: canary for sid in ids}))
        client.get(_url(a, n))
    client.post(_url(a, 1), _answers(sections[0][1:], "Partial", **{sections[0][1]: canary}))  # a blocked Next
    client.get("/")

    _, Response = _models()
    assert Response.objects.filter(assessment=a, notes=canary).count() == 25
    assert canary not in caplog.text
    for record in caplog.records:
        message = record.getMessage()
        assert canary not in message
        assert not re.search(r"\b(Yes|Partial|No)\b", message), message
