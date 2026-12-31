"""Evidence never changes a score or an export (plan T-63, T-68; SC-5, INV-6, INV-9).

The golden answers are entered through the section screens, with files attached on the way. Both exports must
still match the recorded CLI output byte for byte.
"""

import csv
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("media_root")]

GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "golden"
NAMES = ["governance_assessment.csv", "governance_heatmap.csv"]


def _sections():
    from csflite.assessments.lookup import get_lookup

    groups = []
    for row in get_lookup().rows:
        if not groups or groups[-1][0] != row["csf_function"]:
            groups.append((row["csf_function"], []))
        groups[-1][1].append(row["csf_subcategory_id"])
    return [ids for _, ids in groups]


@pytest.mark.usefixtures("local_mode")
def test_exports_with_evidence_attached_match_the_golden_files(client, django_capture_on_commit_callbacks):
    from csflite.assessments.models import Assessment, Evidence

    with open(GOLDEN / "governance_checklist.csv", encoding="utf-8") as f:
        golden = {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}
    a = Assessment.objects.create(label="Golden Org")

    for n, ids in enumerate(_sections(), start=1):
        url = f"/assessments/{a.id}/section/{n}"
        client.post(url, {"attach": ids[0], f"file-{ids[0]}": SimpleUploadedFile("a.pdf", b"a")})
        data = {sid: golden[sid] for sid in ids}
        data[f"file-{ids[-1]}"] = SimpleUploadedFile("b.csv", b"response\nNo\n")
        assert client.post(url, data).status_code == 302
    assert Evidence.objects.count() >= len(_sections())

    def exports():
        out = []
        for name in NAMES:
            out.append(b"".join(client.get(f"/assessments/{a.id}/export/{name}").streaming_content))
        return out

    expected = [(GOLDEN / name).read_bytes() for name in NAMES]
    assert exports() == expected

    first = Evidence.objects.first()
    with django_capture_on_commit_callbacks(execute=True):
        client.post(f"/assessments/{a.id}/evidence/{first.id}/delete")
    a.refresh_from_db()
    assert (a.status, a.results.count()) == ("completed", 1)
    assert exports() == expected
