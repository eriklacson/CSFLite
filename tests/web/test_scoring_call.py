"""The scoring call (plan T-49, T-52; CO-3, CO-6, INV-7; design §5; G-19, F-11).

`csflite.assessments.scoring.score(assessment)` builds the rows from the saved answers, calls
`tools/assess_helpers.py` and saves one Result. Each test imports the code under test inside the test.
"""

import csv
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db

GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "golden"


def _rows():
    from csflite.assessments.lookup import get_lookup

    return get_lookup().rows


def _golden_answers():
    with open(GOLDEN / "governance_checklist.csv", encoding="utf-8", newline="") as f:
        return {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}


def _assessment(answers):
    from csflite.assessments.models import Assessment, Response

    a = Assessment.objects.create(label="Example Org")
    for sid, value in answers.items():
        Response.objects.create(assessment=a, csf_subcategory_id=sid, response=value)
    return a


def test_the_rows_are_sorted_descending_and_named_from_the_lookup(monkeypatch):
    """CO-6."""
    from csflite.assessments.scoring import score
    from tools import assess_helpers

    seen = {}
    real = assess_helpers.generate_governance_assessement

    def spy(checklist, lookup):
        seen["checklist"] = checklist
        return real(checklist, lookup)

    monkeypatch.setattr(assess_helpers, "generate_governance_assessement", spy)
    score(_assessment(_golden_answers()))

    ids = [r["csf_subcategory_id"] for r in seen["checklist"]]
    assert ids == sorted((r["csf_subcategory_id"] for r in _rows()), reverse=True)
    names = {r["csf_subcategory_id"]: r["csf_subcategory_name"] for r in _rows()}
    assert all(r["csf_subcategory_name"] == names[r["csf_subcategory_id"]] for r in seen["checklist"])


@pytest.mark.parametrize("name", ["assessment", "heatmap"])
def test_the_saved_result_matches_the_cli_recording_byte_for_byte(tmp_path, name):
    from csflite.assessments.scoring import score
    from tools.global_helpers import write_to_csv

    result = score(_assessment(_golden_answers()))
    result.refresh_from_db()
    out = tmp_path / f"{name}.csv"
    write_to_csv(getattr(result, f"{name}_json"), out)

    assert out.read_bytes() == (GOLDEN / f"governance_{name}.csv").read_bytes()


def test_one_result_with_the_digest_of_the_loaded_lookup():
    from csflite.assessments.lookup import lookup_digest
    from csflite.assessments.scoring import score

    a = _assessment(_golden_answers())
    result = score(a)

    assert list(a.results.all()) == [result]
    assert result.lookup_digest == lookup_digest()


@pytest.mark.parametrize("gap", ["missing row", "blank answer"])
def test_fewer_than_25_answers_is_refused_and_nothing_is_written(gap):
    """G-19, F-11: a blank is never counted as No."""
    from csflite.assessments.models import Result
    from csflite.assessments.scoring import Unfinished, score

    answers = _golden_answers()
    sid = next(iter(answers))
    if gap == "missing row":
        del answers[sid]
    else:
        answers[sid] = None
    a = _assessment(answers)

    with pytest.raises(Unfinished):
        score(a)
    assert Result.objects.count() == 0


def test_no_answers_is_refused():
    from csflite.assessments.scoring import Unfinished, score

    with pytest.raises(Unfinished):
        score(_assessment({}))


def test_answers_and_notes_are_not_printed_or_logged(capsys, caplog):
    """standards §4."""
    import logging

    from csflite.assessments.scoring import score

    caplog.set_level(logging.DEBUG)
    a = _assessment(_golden_answers())
    r = a.responses.first()
    r.notes = "canary-note@test"
    r.save()
    score(a)

    output = capsys.readouterr().out + caplog.text
    assert "canary-note@test" not in output
    assert "Partial" not in output
