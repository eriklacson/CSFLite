"""A past result does not change when the lookup is reweighted (plan T-49, T-55; SC-4, INV-8).

Each test imports the code under test inside the test.
"""

import csv
import html
import io
import re

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db

TARGET = "GV.PO-01"


def _finish(client, answer_for_target="No"):
    from csflite.assessments.lookup import get_lookup
    from csflite.assessments.models import Assessment

    a = Assessment.objects.create(label="Example Org")
    functions = list(dict.fromkeys(r["csf_function"] for r in get_lookup().rows))
    for n, function in enumerate(functions, 1):
        data = {r["csf_subcategory_id"]: "Yes" for r in get_lookup().rows if r["csf_function"] == function}
        if TARGET in data:
            data[TARGET] = answer_for_target
        client.post(f"/assessments/{a.id}/section/{n}", data)
    return a


def _reweight(tmp_path, monkeypatch, weight):
    """Load a copy of the lookup with a new weight for TARGET, as a restart would."""
    from csflite.assessments import lookup

    with open(settings.CSFLITE_CSF_LOOKUP, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["csf_subcategory_id"] == TARGET:
            row["weight"] = weight
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    path = tmp_path / "csf_lookup.csv"
    path.write_text(out.getvalue(), encoding="utf-8", newline="")
    monkeypatch.setattr(lookup, "_loaded", lookup.load(path))


def _figures(client, a):
    body = client.get(f"/assessments/{a.id}/results").content.decode()
    body = body[body.index("Weighted coverage") :]
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())


@pytest.mark.usefixtures("local_mode")
def test_a_past_result_is_unchanged_and_a_new_assessment_uses_the_new_weight(client, tmp_path, monkeypatch):
    old = _finish(client)
    before_page = _figures(client, old)
    before = old.results.get()

    _reweight(tmp_path, monkeypatch, "5.0")

    assert _figures(client, old) == before_page
    stored = old.results.get()
    assert (stored.assessment_json, stored.heatmap_json, stored.lookup_digest) == (
        before.assessment_json,
        before.heatmap_json,
        before.lookup_digest,
    )

    new = _finish(client).results.get()
    weights = {r["csf_subcategory_id"]: r["weight"] for r in new.assessment_json}
    assert weights[TARGET] == 5.0
    assert new.lookup_digest != before.lookup_digest
    assert _figures(client, new.assessment) != before_page


@pytest.mark.usefixtures("local_mode")
def test_walking_a_completed_assessment_after_reweighting_does_not_rescore_it(client, tmp_path, monkeypatch):
    """INV-33 and INV-8."""
    from csflite.assessments.lookup import get_lookup

    a = _finish(client)
    _reweight(tmp_path, monkeypatch, "5.0")
    last = get_lookup().rows[-1]["csf_function"]
    n = len({r["csf_function"] for r in get_lookup().rows})
    client.post(
        f"/assessments/{a.id}/section/{n}",
        {r["csf_subcategory_id"]: "Yes" for r in get_lookup().rows if r["csf_function"] == last},
    )

    assert a.results.count() == 1
