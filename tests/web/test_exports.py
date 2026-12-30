"""The two CSV exports (plan T-57, T-58; design §8, §13; CO-9, CO-13, INV-9, INV-17, INV-33).

Each test drives the app through its pages. The route does not exist before T-58.
"""

import csv
import io
import tempfile

import pytest
from django.test import Client

pytestmark = pytest.mark.django_db

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
NAMES = ["governance_assessment.csv", "governance_heatmap.csv"]
COLUMNS = {
    "governance_assessment.csv": [
        "csf_subcategory_id",
        "csf_subcategory_name",
        "response",
        "score",
        "weight",
        "recommendation",
        "assessment_score",
        "gap_score",
    ],
    "governance_heatmap.csv": ["csf_subcategory_id", "name", "response", "severity", "gap_score"],
}


def _sections():
    from csflite.assessments.lookup import get_lookup

    groups = []
    for row in get_lookup().rows:
        if not groups or groups[-1][0] != row["csf_function"]:
            groups.append((row["csf_function"], []))
        groups[-1][1].append(row["csf_subcategory_id"])
    return [ids for _, ids in groups]


def _create(label="Example Org"):
    from csflite.assessments.models import Assessment

    return Assessment.objects.create(label=label)


def _finish(client, a, value="Yes", note=""):
    for n, ids in enumerate(_sections(), 1):
        data = {sid: value for sid in ids}
        data.update({f"notes-{sid}": note for sid in ids})
        assert client.post(f"/assessments/{a.id}/section/{n}", data).status_code == 302


def _url(a, name):
    return f"/assessments/{a.id}/export/{name}"


def _download(client, a, name):
    r = client.get(_url(a, name))
    assert r.status_code == 200
    return b"".join(r.streaming_content) if r.streaming else r.content


def _rows(content):
    return list(csv.reader(io.StringIO(content.decode("utf-8"), newline="")))


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("name", NAMES)
def test_the_file_is_an_attachment_with_the_exact_name(client, name):
    """CO-9."""
    a = _create()
    _finish(client, a)

    r = client.get(_url(a, name))

    assert r["Content-Disposition"] == f'attachment; filename="{name}"'
    assert r["Content-Type"] == "text/csv; charset=utf-8"


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("name", NAMES)
def test_the_columns_and_one_row_per_subcategory_with_no_notes(client, name):
    """INV-9: no notes or evidence columns."""
    a = _create()
    _finish(client, a, note="canary-note")

    content = _download(client, a, name)
    rows = _rows(content)

    assert rows[0] == COLUMNS[name]
    assert len(rows) - 1 == sum(len(ids) for ids in _sections())
    assert b"canary-note" not in content


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("name", NAMES)
def test_the_column_order_is_fixed_in_code_not_taken_from_the_stored_json(client, name):
    """CO-13 (CHK-0019 F-7): a database may not keep the JSON key order."""
    from csflite.assessments.models import Result

    a = _create()
    _finish(client, a)
    saved = a.results.get()
    wanted = _download(client, a, name)

    def reversed_keys(rows):
        return [dict(reversed(list(row.items()))) for row in rows]

    Result.objects.create(
        assessment=a,
        assessment_json=reversed_keys(saved.assessment_json),
        heatmap_json=reversed_keys(saved.heatmap_json),
        lookup_digest=saved.lookup_digest,
    )

    assert _download(client, a, name) == wanted


@pytest.mark.usefixtures("local_mode")
def test_export_uses_the_newest_saved_result_and_never_scores(client, monkeypatch):
    """INV-8, INV-33: a reopened assessment exports its newest Result until it is finished again."""
    from tools import assess_helpers

    a = _create()
    _finish(client, a)
    before = _download(client, a, NAMES[0])
    client.post(f"/assessments/{a.id}/section/1", {sid: "No" for sid in _sections()[0]})

    def boom(*args, **kwargs):
        raise AssertionError("an export must not score")

    monkeypatch.setattr(assess_helpers, "generate_governance_assessement", boom)
    monkeypatch.setattr(assess_helpers, "generate_governance_heatmap", boom)

    assert _download(client, a, NAMES[0]) == before


@pytest.mark.usefixtures("local_mode")
def test_export_is_written_by_write_to_csv_and_leaves_no_temporary_file(client, monkeypatch, tmp_path):
    """CO-13."""
    from csflite.assessments import views

    a = _create()
    _finish(client, a)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    written = []
    real = views.write_to_csv

    def spy(dataset, path):
        written.append(path)
        return real(dataset, path)

    monkeypatch.setattr(views, "write_to_csv", spy)
    _download(client, a, NAMES[0])

    assert len(written) == 1
    assert list(tmp_path.iterdir()) == []


@pytest.mark.usefixtures("local_mode")
def test_results_links_to_both_exports(client):
    a = _create()
    _finish(client, a)

    body = client.get(f"/assessments/{a.id}/results").content.decode()

    for name in NAMES:
        assert f'href="{_url(a, name)}"' in body
    assert "disabled" not in body


@pytest.mark.usefixtures("local_mode")
def test_what_has_no_export_is_a_404(client):
    a = _create()
    unfinished = client.get(_url(a, NAMES[0]))
    _finish(client, a)

    assert unfinished.status_code == 404
    assert client.get(_url(a, "other.csv")).status_code == 404
    assert client.get(f"/assessments/00000000-0000-0000-0000-000000000000/export/{NAMES[0]}").status_code == 404
    assert client.post(_url(a, NAMES[0])).status_code == 405


@pytest.mark.parametrize("name", NAMES)
def test_an_export_with_no_session_goes_to_login(client, settings, name):
    """INV-17, with CSFLITE_PUBLIC=true."""
    from tests.web.conftest import use_mode

    use_mode(settings)
    a = _create()
    _finish(client, a)
    use_mode(settings, CSFLITE_PUBLIC="true", CSFLITE_PASSWORD="canary-password-for-this-test")  # noqa: S106

    r = Client(**HTTPS).get(_url(a, name))

    assert r.status_code == 302
    assert r["Location"] == "/login"
