"""The Results screen and finishing an assessment (plan T-49, T-54; INV-17, INV-33; G-19, F-11).

Each test drives the app through its pages. The Result model is imported inside the helpers.
"""

import html
import re

import pytest
from django.test import Client

pytestmark = pytest.mark.django_db

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
NOT_FINISHED = "This assessment is not finished."


def _sections():
    from csflite.assessments.lookup import get_lookup

    groups = []
    for row in get_lookup().rows:
        if not groups or groups[-1][0] != row["csf_function"]:
            groups.append((row["csf_function"], []))
        groups[-1][1].append(row)
    return groups


def _create():
    from csflite.assessments.models import Assessment

    return Assessment.objects.create(label="Example Org")


def _results():
    from csflite.assessments.models import Result

    return Result.objects


def _next(client, a, n, value="Yes", overrides=None):
    ids = [r["csf_subcategory_id"] for r in _sections()[n - 1][1]]
    data = {sid: (overrides or {}).get(sid, value) for sid in ids}
    return client.post(f"/assessments/{a.id}/section/{n}", data)


def _finish(client, a, value="Yes", overrides=None):
    for n in range(1, len(_sections()) + 1):
        r = _next(client, a, n, value, overrides)
    return r


def _page(client, a):
    r = client.get(f"/assessments/{a.id}/results")
    assert r.status_code == 200
    return r.content.decode()


def _text(body):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())


def _element(body, attr, value):
    found = re.search(rf'<(\w+)[^>]*\sdata-{attr}="{re.escape(value)}"[^>]*>(.*?)</\1>', body, re.S)
    assert found, f"no element with data-{attr}={value}"
    return _text(found.group(2))


# --- finishing (INV-33) --------------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_next_on_the_last_section_completes_and_writes_one_result(client):
    a = _create()
    r = _finish(client, a)
    a.refresh_from_db()

    assert r["Location"] == f"/assessments/{a.id}/results"
    assert a.status == "completed"
    assert a.completed_at is not None
    assert _results().filter(assessment=a).count() == 1


@pytest.mark.usefixtures("local_mode")
def test_next_on_an_earlier_section_writes_no_result(client):
    a = _create()
    for n in range(1, len(_sections())):
        _next(client, a, n)

    assert _results().count() == 0


@pytest.mark.usefixtures("local_mode")
def test_an_unchanged_walk_through_writes_no_new_result(client):
    a = _create()
    _finish(client, a)
    a.refresh_from_db()
    first_completed = a.completed_at

    _finish(client, a)
    a.refresh_from_db()

    assert _results().count() == 1
    assert a.status == "completed"
    assert a.completed_at == first_completed


@pytest.mark.usefixtures("local_mode")
def test_finishing_again_after_a_change_writes_a_new_result_and_keeps_the_old(client):
    a = _create()
    _finish(client, a)
    old = _results().get()

    _next(client, a, 1, "No")
    a.refresh_from_db()
    assert (a.status, a.completed_at) == ("in_progress", None)
    _next(client, a, len(_sections()))
    a.refresh_from_db()

    assert a.status == "completed"
    assert a.completed_at is not None
    assert _results().count() == 2
    assert _results().get(pk=old.pk).assessment_json == old.assessment_json
    assert "100%" not in _element(_page(client, a), "figure", "coverage")


# --- blank answers (G-19, F-11) ------------------------------------------------------------------


@pytest.mark.usefixtures("local_mode")
def test_next_on_the_last_section_with_blanks_saves_but_does_not_score(client):
    a = _create()
    last = len(_sections())
    _next(client, a, 1)

    r = _next(client, a, last)
    a.refresh_from_db()

    assert r.status_code == 302
    assert r["Location"] == f"/assessments/{a.id}/results"
    assert a.status == "in_progress"
    assert a.completed_at is None
    assert _results().count() == 0
    assert a.responses.count() == len(_sections()[0][1]) + len(_sections()[-1][1])


@pytest.mark.usefixtures("local_mode")
def test_unfinished_results_link_to_the_first_section_with_a_blank(client):
    a = _create()
    _next(client, a, 1)
    _next(client, a, len(_sections()))

    body = _page(client, a)

    assert NOT_FINISHED in _text(body)
    assert f'href="/assessments/{a.id}/section/2"' in body
    assert "data-figure" not in body
    assert "Gap heatmap" not in body


@pytest.mark.usefixtures("local_mode")
def test_all_answered_but_never_finished_links_to_the_last_section(client):
    """Answer the last section first, then the others. There is no blank left, and no Result yet."""
    a = _create()
    last = len(_sections())
    _next(client, a, last)
    for n in range(1, last):
        _next(client, a, n)

    body = _page(client, a)

    assert NOT_FINISHED in _text(body)
    assert f'href="/assessments/{a.id}/section/{last}"' in body
    _next(client, a, last)
    assert _results().count() == 1


@pytest.mark.usefixtures("local_mode")
def test_a_new_assessment_has_unfinished_results(client):
    a = _create()
    body = _page(client, a)

    assert NOT_FINISHED in _text(body)
    assert f'href="/assessments/{a.id}/section/1"' in body


# --- the figures ---------------------------------------------------------------------------------


@pytest.fixture
def mixed(client):
    """A finished assessment: Govern all No, one Identify Partial, everything else Yes."""
    govern = [r["csf_subcategory_id"] for r in _sections()[0][1]]
    partial = _sections()[1][1][0]["csf_subcategory_id"]
    a = _create()
    _finish(client, a, overrides={**{sid: "No" for sid in govern}, partial: "Partial"})
    rows = [r for _, group in _sections() for r in group]
    score = {r["csf_subcategory_id"]: 1.0 for r in rows}
    score.update({sid: 0.0 for sid in govern})
    score[partial] = 0.5
    weight = {r["csf_subcategory_id"]: float(r["weight"]) for r in rows}
    return a, score, weight


@pytest.mark.usefixtures("local_mode")
def test_coverage_and_weighted_points(client, mixed):
    a, score, weight = mixed
    earned = sum(score[s] * weight[s] for s in score)
    total = sum(weight.values())
    body = _page(client, a)

    assert _element(body, "figure", "coverage") == f"{int(earned / total * 100 + 0.5)}%"
    assert f"{earned:.2f} of {total:.2f} weighted points · 25 items" in _text(body)


@pytest.mark.usefixtures("local_mode")
def test_severity_counts(client, mixed):
    a, score, _ = mixed
    body = _page(client, a)

    for level, wanted in (("high", 0.0), ("medium", 0.5), ("none", 1.0)):
        count = sum(1 for v in score.values() if v == wanted)
        assert _element(body, "severity", level).endswith(str(count)), level
    assert "Low — covered" not in _text(body)


@pytest.mark.usefixtures("local_mode")
def test_coverage_per_csf_group(client, mixed):
    a, score, weight = mixed
    body = _page(client, a)

    for function, rows in _sections():
        ids = [r["csf_subcategory_id"] for r in rows]
        pct = sum(score[s] * weight[s] for s in ids) / sum(weight[s] for s in ids) * 100
        assert _element(body, "group", function) == f"{function} {int(pct + 0.5)}%"


@pytest.mark.usefixtures("local_mode")
def test_heatmap_is_sorted_by_gap_then_id(client, mixed):
    a, score, weight = mixed
    body = _page(client, a)
    gap = {s: weight[s] - score[s] * weight[s] for s in score}

    shown = re.findall(r'data-cell="([^"]+)"', body)

    assert shown == sorted(score, key=lambda s: (-gap[s], s))
    assert f"No · gap {gap[shown[0]]:.2f}" in _element(body, "cell", shown[0])


@pytest.mark.usefixtures("local_mode")
def test_start_over_and_the_disabled_exports(client, mixed):
    a, _, _ = mixed
    body = _page(client, a)

    assert 'href="/assessments/new"' in body
    assert len(re.findall(r"<button[^>]*disabled[^>]*>Export", body)) == 2
    assert "—</span>" not in body
    assert "Nothing you enter is saved" not in body


@pytest.mark.usefixtures("local_mode")
def test_the_page_shows_the_saved_result_and_never_scores(client, mixed, monkeypatch):
    from tools import assess_helpers

    a, _, _ = mixed
    before = _page(client, a)

    def boom(*args, **kwargs):
        raise AssertionError("the Results screen must not score")

    monkeypatch.setattr(assess_helpers, "generate_governance_assessement", boom)
    monkeypatch.setattr(assess_helpers, "generate_governance_heatmap", boom)

    assert _element(_page(client, a), "figure", "coverage") == _element(before, "figure", "coverage")
    assert _results().count() == 1


@pytest.mark.usefixtures("local_mode")
def test_a_reopened_assessment_still_shows_the_newest_result(client, mixed):
    """INV-33: the newest Result, until the assessment is finished again."""
    a, _, _ = mixed
    before = _element(_page(client, a), "figure", "coverage")
    _next(client, a, 1, "Yes")

    assert _element(_page(client, a), "figure", "coverage") == before


# --- public mode (INV-17) ------------------------------------------------------------------------


@pytest.mark.usefixtures("public_mode")
def test_results_with_no_session_goes_to_login():
    """INV-17, with CSFLITE_PUBLIC=true (the `public_mode` fixture)."""
    a = _create()
    _results()
    r = Client(**HTTPS).get(f"/assessments/{a.id}/results")

    assert r.status_code == 302
    assert r["Location"] == "/login"
