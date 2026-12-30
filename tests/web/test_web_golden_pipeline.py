"""Parity gate: golden answers entered through the web form give byte-identical exports (T-57, T-59; SC-2, INV-9).

The recordings in tests/fixtures/golden/ were produced by the CLI. A failure means the web app and the CLI
disagree. Never loosen the comparison.
"""

import csv
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db

GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "golden"


@pytest.fixture
def finished(client, local_mode):
    """Create an assessment on the Scope screen and enter the golden answers, section by section."""
    from csflite.assessments.lookup import get_lookup

    with open(GOLDEN / "governance_checklist.csv", encoding="utf-8", newline="") as f:
        answers = {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}

    location = client.post("/assessments/new", {"organization": "Golden Org"})["Location"]
    assessment_id = location.split("/")[2]
    rows = get_lookup().rows
    for n, function in enumerate(dict.fromkeys(r["csf_function"] for r in rows), 1):
        ids = [r["csf_subcategory_id"] for r in rows if r["csf_function"] == function]
        response = client.post(f"/assessments/{assessment_id}/section/{n}", {sid: answers[sid] for sid in ids})
        assert response.status_code == 302
    return assessment_id


@pytest.mark.parametrize("name", ["governance_assessment.csv", "governance_heatmap.csv"])
def test_the_web_export_matches_the_cli_recording_byte_for_byte(client, finished, name):
    response = client.get(f"/assessments/{finished}/export/{name}")

    assert response.status_code == 200
    content = b"".join(response.streaming_content) if response.streaming else response.content
    assert content == (GOLDEN / name).read_bytes()
