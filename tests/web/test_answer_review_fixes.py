"""Step 6 review fixes (CHK-0017 F-3 and F-5, architect 2026-12-29).

F-3 (INV-33): only a changed answer or note reopens a completed assessment. Reopening clears `completed_at`.
F-5 (INV-36): a note is at most 10,000 characters, on every route. The form refuses a longer one, and so does the
model, which the Step 10 import also saves through.

Each test imports the code under test inside the test, so the file is collected before it exists.
"""

from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.django_db

NOTES_MAX = 10_000
TOO_LONG = "Use 10,000 characters or fewer."
DONE_AT = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def _models():
    from csflite.assessments.models import Assessment, Response

    return Assessment, Response


def _first_section():
    from csflite.assessments.lookup import get_lookup

    rows = get_lookup().rows
    return [r["csf_subcategory_id"] for r in rows if r["csf_function"] == rows[0]["csf_function"]]


def _completed_with_answers(value="Yes", note=""):
    """A completed assessment whose first section is already saved."""
    Assessment, Response = _models()
    a = Assessment.objects.create(label="Example Org", status="completed", completed_at=DONE_AT)
    for sid in _first_section():
        Response.objects.create(assessment=a, csf_subcategory_id=sid, response=value, notes=note)
    return a


def _post(client, a, value="Yes", **notes):
    data = {sid: value for sid in _first_section()}
    for sid in _first_section():
        data[f"notes-{sid}"] = notes.get(sid, "")
    return client.post(f"/assessments/{a.id}/section/1", data)


# --- F-3: only a real change reopens -------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_an_unchanged_section_leaves_a_completed_assessment_alone(client):
    a = _completed_with_answers("Yes")

    r = _post(client, a, "Yes")
    a.refresh_from_db()

    assert r.status_code == 302
    assert a.status == "completed"
    assert a.completed_at == DONE_AT


@pytest.mark.usefixtures("local_mode")
def test_a_changed_answer_reopens_and_clears_completed_at(client):
    a = _completed_with_answers("Yes")

    _post(client, a, "No")
    a.refresh_from_db()

    assert a.status == "in_progress"
    assert a.completed_at is None


@pytest.mark.usefixtures("local_mode")
def test_a_changed_note_alone_reopens(client):
    a = _completed_with_answers("Yes")
    sid = _first_section()[0]

    _post(client, a, "Yes", **{sid: "New note"})
    a.refresh_from_db()

    assert a.status == "in_progress"
    assert a.completed_at is None


@pytest.mark.usefixtures("local_mode")
def test_an_unchanged_section_does_not_rewrite_the_rows(client):
    a = _completed_with_answers("Yes")
    _, Response = _models()
    before = {r.pk: r.updated_at for r in Response.objects.filter(assessment=a)}

    _post(client, a, "Yes")

    assert {r.pk: r.updated_at for r in Response.objects.filter(assessment=a)} == before


# --- F-5: the notes limit ------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_a_note_of_10000_characters_is_saved(client):
    Assessment, Response = _models()
    a = Assessment.objects.create(label="Example Org")
    sid = _first_section()[0]

    r = _post(client, a, "Yes", **{sid: "x" * NOTES_MAX})

    assert r.status_code == 302
    assert len(Response.objects.get(assessment=a, csf_subcategory_id=sid).notes) == NOTES_MAX


@pytest.mark.usefixtures("local_mode")
def test_a_longer_note_blocks_next_and_saves_nothing(client):
    Assessment, Response = _models()
    a = Assessment.objects.create(label="Example Org")
    sid = _first_section()[0]

    r = _post(client, a, "Yes", **{sid: "x" * (NOTES_MAX + 1)})

    assert r.status_code == 200
    assert TOO_LONG in r.content.decode()
    assert Response.objects.filter(assessment=a).count() == 0
    a.refresh_from_db()
    assert a.status == "draft"


def test_the_model_refuses_a_longer_note():
    """Every route, the Step 10 import included, saves through the model."""
    from django.core.exceptions import ValidationError

    Assessment, Response = _models()
    a = Assessment.objects.create(label="Example Org")

    with pytest.raises(ValidationError):
        Response.objects.create(
            assessment=a, csf_subcategory_id=_first_section()[0], response="Yes", notes="x" * (NOTES_MAX + 1)
        )
    assert Response.objects.count() == 0
