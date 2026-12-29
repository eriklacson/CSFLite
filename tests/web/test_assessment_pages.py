"""The assessment list, the Scope screen and real assessment IDs (plan T-40, T-42; design §13; INV-17, INV-19, INV-33).

Each test imports the code under test inside the test, so the file is collected before it exists.
No-session tests send their requests as HTTPS, so the public-mode redirect does not hide the login check.
"""

import logging
import secrets
import uuid

import pytest
from django.test import Client

pytestmark = pytest.mark.django_db

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}


def _model():
    from csflite.assessments.models import Assessment

    return Assessment


def _lookup_rows():
    from csflite.assessments.lookup import get_lookup

    return get_lookup().rows


def _sections():
    """The lookup rows grouped by CSF Function, in file order."""
    groups = []
    for row in _lookup_rows():
        if not groups or groups[-1][0] != row["csf_function"]:
            groups.append((row["csf_function"], []))
        groups[-1][1].append(row)
    return groups


def _create(label="Example Org"):
    return _model().objects.create(label=label)


# --- the list at / -------------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_list_starts_empty(client):
    r = client.get("/")

    assert r.status_code == 200
    assert b"No assessments yet" in r.content
    assert b'href="/assessments/new"' in r.content


@pytest.mark.usefixtures("local_mode")
def test_list_shows_assessments_newest_first(client):
    """standards §6 (G-22): no pagination, newest first."""
    _create("First Org")
    _create("Second Org")

    body = client.get("/").content.decode()

    assert "First Org" in body
    assert "Second Org" in body
    assert body.index("Second Org") < body.index("First Org")


@pytest.mark.usefixtures("local_mode")
def test_list_links_each_assessment(client):
    a = _create()

    assert f'href="/assessments/{a.id}/section/1"'.encode() in client.get("/").content


# --- the Scope screen ----------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_scope_shows_an_empty_form(client):
    body = client.get("/assessments/new").content.decode()

    assert 'name="organization"' in body
    assert 'method="post"' in body
    assert "Acme Health Systems" not in body


@pytest.mark.usefixtures("local_mode")
def test_scope_creates_an_assessment_and_opens_section_1(client):
    r = client.post("/assessments/new", {"organization": "Example Org"})

    Assessment = _model()
    a = Assessment.objects.get()
    assert a.label == "Example Org"
    assert a.status == "draft"  # INV-33
    assert r.status_code == 302
    assert r["Location"] == f"/assessments/{a.id}/section/1"


@pytest.mark.usefixtures("local_mode")
def test_scope_trims_the_name(client):
    client.post("/assessments/new", {"organization": "  Example Org  "})

    assert _model().objects.get().label == "Example Org"


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("name", ["", "   "])
def test_scope_rejects_a_blank_name(client, name):
    r = client.post("/assessments/new", {"organization": name})

    assert r.status_code == 200
    assert b"Enter the organization name." in r.content
    assert _model().objects.count() == 0


@pytest.mark.usefixtures("local_mode")
def test_scope_counts_come_from_the_lookup(client):
    body = client.get("/assessments/new").content.decode()
    groups = _sections()

    assert f"{len(_lookup_rows())} questions · {len(groups)} screens" in body
    for function, rows in groups:
        assert function in body
        assert f"{len(rows)} q" in body


@pytest.mark.usefixtures("local_mode")
def test_scope_post_needs_a_csrf_token():
    """INV-19."""
    r = Client(enforce_csrf_checks=True).post("/assessments/new", {"organization": "Example Org"})

    assert r.status_code == 403
    assert _model().objects.count() == 0


# --- real IDs ------------------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("path", ["/assessments/{id}/section/1", "/assessments/{id}/results"])
def test_unknown_assessment_is_a_404(client, path):
    assert client.get(path.format(id=uuid.uuid4())).status_code == 404


@pytest.mark.usefixtures("local_mode")
def test_section_shows_the_assessment_label(client):
    a = _create("Example Org")

    assert b"Example Org" in client.get(f"/assessments/{a.id}/section/1").content


@pytest.mark.usefixtures("local_mode")
def test_each_section_shows_its_lookup_rows(client):
    a = _create()
    groups = _sections()
    every_id = [row["csf_subcategory_id"] for row in _lookup_rows()]

    for n, (function, rows) in enumerate(groups, start=1):
        body = client.get(f"/assessments/{a.id}/section/{n}").content.decode()
        mine = [row["csf_subcategory_id"] for row in rows]
        assert function in body
        for sid in every_id:
            assert (sid in body) == (sid in mine), f"section {n}: {sid}"

    assert client.get(f"/assessments/{a.id}/section/{len(groups) + 1}").status_code == 404


@pytest.mark.usefixtures("local_mode")
def test_id_am_01_shows_the_lookups_question(client):
    from django.utils.html import escape

    a = _create()
    row = next(r for r in _lookup_rows() if r["csf_subcategory_id"] == "ID.AM-01")
    n = [f for f, _ in _sections()].index(row["csf_function"]) + 1

    assert escape(row["question"]) in client.get(f"/assessments/{a.id}/section/{n}").content.decode()


@pytest.mark.usefixtures("local_mode")
def test_results_page_opens_for_a_real_assessment(client):
    a = _create("Example Org")
    r = client.get(f"/assessments/{a.id}/results")

    assert r.status_code == 200
    assert b"Example Org" in r.content


# --- public mode: no session (INV-17) ------------------------------------------------------------


@pytest.mark.usefixtures("public_mode")
@pytest.mark.parametrize("path", ["/", "/assessments/new", "/assessments/{id}/section/1", "/assessments/{id}/results"])
def test_pages_refuse_a_request_with_no_session(path):
    """INV-17, with CSFLITE_PUBLIC=true (the `public_mode` fixture)."""
    a = _create()
    r = Client(**HTTPS).get(path.format(id=a.id))

    assert r.status_code == 302
    assert r["Location"] == "/login"


@pytest.mark.usefixtures("public_mode")
def test_scope_post_with_no_session_creates_nothing():
    """INV-17, with CSFLITE_PUBLIC=true."""
    r = Client(**HTTPS).post("/assessments/new", {"organization": "Example Org"})

    assert r.status_code in (302, 403)
    assert _model().objects.count() == 0


# --- logs (standards §4) -------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_organization_name_never_reaches_the_logs(client, caplog):
    canary = f"canary-{secrets.token_hex(8)}@test"
    caplog.set_level(logging.DEBUG)

    r = client.post("/assessments/new", {"organization": canary})
    a = _model().objects.get()
    client.get(r["Location"])
    client.get("/")
    client.get(f"/assessments/{a.id}/results")
    client.post("/assessments/new", {"organization": " "})

    assert a.label == canary
    assert canary not in caplog.text
    for record in caplog.records:
        assert canary not in record.getMessage()
