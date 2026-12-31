"""Scoring and saving an import (plan T-71, T-73; INV-2, INV-4, INV-33; design §14; standards §4).

A good file makes one completed assessment with 25 responses and one Result, in one transaction. A rejected
or failed import leaves nothing behind.
"""

import csv
import io
import logging
import secrets
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = pytest.mark.django_db

URL = "/assessments/import"
GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "golden" / "governance_checklist.csv"
UNKNOWN = "ZZ.ZZ-99"


def _rows():
    with open(GOLDEN, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _csv(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def _post(client, content, organization="Example Org"):
    return client.post(URL, {"organization": organization, "file": SimpleUploadedFile("checklist.csv", content)})


def _counts():
    from csflite.assessments.models import Assessment, Response, Result

    return Assessment.objects.count(), Response.objects.count(), Result.objects.count()


@pytest.mark.usefixtures("local_mode")
def test_a_good_file_is_saved_as_completed_with_its_result(client):
    from csflite.assessments.models import Assessment

    response = _post(client, GOLDEN.read_bytes(), organization="  Example Org  ")

    assessment = Assessment.objects.get()
    assert response.status_code == 302
    assert response["Location"] == f"/assessments/{assessment.id}/results"
    assert (assessment.label, assessment.status) == ("Example Org", "completed")
    assert assessment.completed_at is not None
    assert _counts() == (1, 25, 1)
    saved = dict(assessment.responses.values_list("csf_subcategory_id", "response"))
    assert saved == {r["csf_subcategory_id"]: r["response"] for r in _rows()}


@pytest.mark.usefixtures("local_mode")
def test_a_byte_order_mark_and_windows_line_ends_are_accepted(client):
    """Excel writes both."""
    content = b"\xef\xbb\xbf" + _csv(_rows())

    assert _post(client, content).status_code == 302
    assert _counts() == (1, 25, 1)


@pytest.mark.usefixtures("local_mode")
def test_notes_are_kept(client):
    """Design §14: the import keeps the notes column."""
    from csflite.assessments.models import Response

    rows = _rows()
    rows[0]["notes"] = "  first line\nsecond, with a comma "
    rows[1]["notes"] = "n" * 10_000

    assert _post(client, _csv(rows)).status_code == 302
    for row in rows[:2]:
        assert Response.objects.get(csf_subcategory_id=row["csf_subcategory_id"]).notes == row["notes"]


@pytest.mark.usefixtures("local_mode")
def test_a_file_without_a_notes_column_is_imported(client):
    rows = [{k: v for k, v in r.items() if k != "notes"} for r in _rows()]

    assert _post(client, _csv(rows)).status_code == 302
    assert _counts() == (1, 25, 1)


@pytest.mark.usefixtures("local_mode")
def test_names_come_from_the_lookup(client):
    """Design §14: the file's name and function columns are ignored."""
    from csflite.assessments.lookup import get_lookup
    from csflite.assessments.models import Result

    rows = _rows()
    for row in rows:
        row["csf_subcategory_name"] = "Made-up name"
        row["csf_function"] = "Made-up function"

    assert _post(client, _csv(rows)).status_code == 302
    names = {r["csf_subcategory_id"]: r["csf_subcategory_name"] for r in get_lookup().rows}
    saved = Result.objects.get().assessment_json
    assert {r["csf_subcategory_id"]: r["csf_subcategory_name"] for r in saved} == names


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("swap", [True, False], ids=["in place of a real ID", "as a 26th row"])
def test_an_unknown_id_is_rejected_by_the_scoring_guard(client, swap):
    rows = _rows()
    if swap:
        rows[0]["csf_subcategory_id"] = UNKNOWN
    else:
        rows.append({**rows[0], "csf_subcategory_id": UNKNOWN})

    response = _post(client, _csv(rows))

    assert response.status_code == 200
    assert f"Subcategory not found in CSF lookup: {UNKNOWN}" in response.content.decode()
    assert _counts() == (0, 0, 0)


@pytest.mark.usefixtures("local_mode")
def test_the_unknown_id_check_is_the_scoring_call(client, monkeypatch):
    """CO-5: the check stays in the scoring layer. Intake does not repeat it."""
    from tools import assess_helpers

    def refuse(checklist, lookup):
        raise ValueError("Subcategory not found in CSF lookup: from-the-guard")

    monkeypatch.setattr(assess_helpers, "generate_governance_assessement", refuse)

    response = _post(client, GOLDEN.read_bytes())

    assert response.status_code == 200
    assert "from-the-guard" in response.content.decode()
    assert _counts() == (0, 0, 0)


@pytest.mark.parametrize(
    "target",
    [
        "csflite.assessments.models.Response.save",
        "csflite.assessments.models.Result.save",
        "tools.assess_helpers.generate_governance_heatmap",
    ],
)
@pytest.mark.usefixtures("local_mode")
def test_nothing_is_left_after_a_failure(client, monkeypatch, target):
    """INV-2: one transaction."""

    def fail(*args, **kwargs):
        raise RuntimeError("forced failure")

    monkeypatch.setattr(target, fail)

    with pytest.raises(RuntimeError, match="forced failure"):
        _post(client, GOLDEN.read_bytes())
    assert _counts() == (0, 0, 0)


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("good", [True, False], ids=["accepted", "rejected"])
def test_the_organization_name_and_notes_are_never_logged(client, caplog, good):
    canary = f"canary-{secrets.token_hex(8)}"
    rows = _rows()
    rows[0]["notes"] = f"{canary}-notes"
    if not good:
        rows[1]["response"] = f"{canary}-response"

    with caplog.at_level(logging.DEBUG):
        response = _post(client, _csv(rows), organization=f"{canary}-org")

    assert response.status_code == (302 if good else 200)
    assert canary not in caplog.text
