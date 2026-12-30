"""Totals over rows that `assess_helpers` has already scored (plan T-49, T-53; CO-3, CO-10).

Each test imports the code under test inside the test.
"""

import os
import sys

import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def _row(sid, weight, score):
    """A scored row. The formatted score strings are wrong on purpose: reporting must not read them."""
    return {
        "csf_subcategory_id": sid,
        "weight": weight,
        "score": score,
        "assessment_score": "999.00",
        "gap_score": "999.00",
    }


ROWS = [_row("PR.AA-01", 1.5, 0.0), _row("GV.PO-01", 1.5, 1.0), _row("GV.RR-01", 1.2, 0.5), _row("RC.RP-01", 1.0, 1.0)]


def test_coverage_is_earned_weight_over_total_weight():
    from tools.report_helpers import coverage

    result = coverage(ROWS)

    assert result["earned"] == pytest.approx(3.1)
    assert result["total"] == pytest.approx(5.2)
    assert result["percent"] == pytest.approx(3.1 / 5.2 * 100)


def test_coverage_of_no_rows_is_zero():
    from tools.report_helpers import coverage

    assert coverage([]) == {"earned": 0, "total": 0, "percent": 0.0}


def test_coverage_per_csf_group_in_framework_order():
    from tools.report_helpers import coverage_by_group

    groups = coverage_by_group(ROWS)

    assert [g["group"] for g in groups] == ["Govern", "Protect", "Recover"]
    assert groups[0]["percent"] == pytest.approx(2.1 / 2.7 * 100)
    assert groups[1]["percent"] == 0.0
    assert groups[2]["percent"] == 100.0


def test_severity_counts_name_every_level():
    from tools.report_helpers import severity_counts

    heatmap = [{"severity": "high"}, {"severity": "none"}, {"severity": "high"}]

    assert severity_counts(heatmap) == {"high": 2, "medium": 0, "none": 1}


def test_the_functions_do_not_change_their_input():
    from tools.report_helpers import coverage, coverage_by_group

    rows = [dict(r) for r in ROWS]
    coverage(rows)
    coverage_by_group(rows)

    assert rows == ROWS
