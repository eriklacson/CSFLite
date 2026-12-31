"""Import parity: the golden checklist imported gives byte-identical exports (plan T-71, T-74; SC-2, INV-9).

The recordings in tests/fixtures/golden/ were produced by the CLI. Never loosen the comparison.
"""

from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = pytest.mark.django_db

GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "golden"


@pytest.fixture
def imported(client, local_mode):
    content = (GOLDEN / "governance_checklist.csv").read_bytes()
    response = client.post(
        "/assessments/import",
        {"organization": "Golden Org", "file": SimpleUploadedFile("governance_checklist.csv", content)},
    )
    assert response.status_code == 302
    return response["Location"].split("/")[2]


@pytest.mark.parametrize("name", ["governance_assessment.csv", "governance_heatmap.csv"])
def test_the_export_of_an_import_matches_the_cli_recording_byte_for_byte(client, imported, name):
    response = client.get(f"/assessments/{imported}/export/{name}")

    assert response.status_code == 200
    content = b"".join(response.streaming_content) if response.streaming else response.content
    assert content == (GOLDEN / name).read_bytes()
