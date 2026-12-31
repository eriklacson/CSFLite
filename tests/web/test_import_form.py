"""The import page and its checks (plan T-71, T-72; CO-5, INV-1, INV-2, INV-35, INV-36, F-7).

The file is posted as `file`, the organization name as `organization`. A rejected file is shown the page again
with the reason and creates nothing. CSFLITE_PUBLIC is turned on for the no-session test.
"""

import csv
import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = pytest.mark.django_db

URL = "/assessments/import"
HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "golden" / "governance_checklist.csv"
MAX_BYTES = 1_048_576
SID = "GV.PO-01"


def _rows():
    with open(GOLDEN, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _csv(rows, columns=None):
    columns = columns or list(rows[0])
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def _post(client, content, organization="Example Org", name="checklist.csv"):
    return client.post(URL, {"organization": organization, "file": SimpleUploadedFile(name, content)})


def _count():
    from csflite.assessments.models import Assessment

    return Assessment.objects.count()


def _rejected(response, *texts):
    """The page is shown again, names each of `texts`, and nothing was created."""
    assert response.status_code == 200
    body = response.content.decode()
    assert 'name="file"' in body
    for text in texts:
        assert text in body
    assert _count() == 0


@pytest.mark.usefixtures("local_mode")
def test_the_page_has_the_name_and_file_fields(client):
    response = client.get(URL)

    body = response.content.decode()
    assert response.status_code == 200
    assert 'enctype="multipart/form-data"' in body
    assert 'name="organization"' in body
    assert 'name="file"' in body
    assert "csrfmiddlewaretoken" in body


@pytest.mark.usefixtures("local_mode")
def test_the_list_links_to_the_import_page(client):
    assert f'href="{URL}"' in client.get("/").content.decode()


def test_the_page_refuses_a_request_with_no_session(client, public_mode):
    """INV-17, with CSFLITE_PUBLIC on."""
    for response in (client.get(URL, **HTTPS), client.post(URL, {"organization": "X"}, **HTTPS)):
        assert response.status_code == 302
        assert response["Location"] == "/login"
    assert _count() == 0


@pytest.mark.usefixtures("local_mode")
def test_a_post_without_a_csrf_token_is_refused():
    from django.test import Client

    client = Client(enforce_csrf_checks=True)

    assert _post(client, GOLDEN.read_bytes()).status_code == 403
    assert _count() == 0


@pytest.mark.usefixtures("local_mode")
def test_a_missing_file_is_rejected(client):
    _rejected(client.post(URL, {"organization": "Example Org"}), "Choose a CSV file.")


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("organization", ["   ", "x" * 201])
def test_the_organization_name_is_checked(client, organization):
    """INV-35."""
    assert _post(client, GOLDEN.read_bytes(), organization=organization).status_code == 200
    assert _count() == 0


@pytest.mark.usefixtures("local_mode")
def test_a_file_over_1_mb_is_rejected(client):
    _rejected(_post(client, b"x" * (MAX_BYTES + 1)), "The file is larger than 1 MB.")


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("content", [b"\xff\xfe\x00bad", "Organizaci\u00f3n".encode("latin-1")])
def test_a_file_that_is_not_utf_8_is_rejected(client, content):
    _rejected(_post(client, content), "The file is not a UTF-8 CSV file.")


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("column", ["csf_function", "csf_subcategory_id", "csf_subcategory_name", "response"])
def test_a_required_column_that_is_missing_is_named(client, column):
    columns = [c for c in _rows()[0] if c != column]

    _rejected(_post(client, _csv(_rows(), columns)), f"Missing columns: {column}.")


@pytest.mark.usefixtures("local_mode")
def test_a_missing_subcategory_is_named(client):
    rows = [r for r in _rows() if r["csf_subcategory_id"] != SID]

    _rejected(_post(client, _csv(rows)), f"Missing subcategories: {SID}.")


@pytest.mark.usefixtures("local_mode")
def test_a_repeated_subcategory_is_named(client):
    rows = _rows()

    _rejected(_post(client, _csv(rows + rows[:1])), f"Repeated subcategories: {rows[0]['csf_subcategory_id']}.")


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("answer", ["", "yes", "YES", " Yes", "Yes ", "N/A", "Partially"])
def test_a_response_that_is_not_exact_is_rejected_and_named(client, answer):
    """INV-1: case-sensitive, no synonyms, no trimming, no default."""
    rows = _rows()
    rows[3]["response"] = answer
    sid = rows[3]["csf_subcategory_id"]

    _rejected(_post(client, _csv(rows)), f"Response must be exactly Yes, Partial or No: {sid}.")


@pytest.mark.usefixtures("local_mode")
def test_a_row_without_a_subcategory_id_is_rejected_with_its_line(client):
    content = GOLDEN.read_bytes().rstrip(b"\r\n") + b"\n,,,,,,\n"

    _rejected(_post(client, content), "Line 27 has no subcategory ID.")


@pytest.mark.usefixtures("local_mode")
def test_a_row_with_more_values_than_the_header_is_rejected(client):
    content = GOLDEN.read_bytes().rstrip(b"\r\n") + b",extra\n"

    _rejected(_post(client, content), "Line 26 has more values than the header.")


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("length", [10_001, 200_000])
def test_notes_over_10000_characters_name_the_subcategory(client, length):
    """INV-36, also past the CSV reader's own field limit."""
    rows = _rows()
    rows[0]["notes"] = "n" * length

    _rejected(_post(client, _csv(rows)), f"Notes are longer than 10,000 characters: {rows[0]['csf_subcategory_id']}.")


@pytest.mark.usefixtures("local_mode")
def test_every_problem_is_reported_at_once(client):
    rows = _rows()
    rows[1]["response"] = "maybe"
    gone = rows.pop(0)["csf_subcategory_id"]

    _rejected(_post(client, _csv(rows)), gone, rows[0]["csf_subcategory_id"])
