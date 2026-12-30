"""
Totals for the results screen, over rows that `assess_helpers` has already scored.

This is reporting, not scoring (CO-3, ADR-0013). It sums the raw `score` and `weight` values, never the
formatted score strings. Every function is pure.
"""

# CSF 2.0 Function codes, in the framework's order. A subcategory ID starts with its Function's code.
GROUPS = {"GV": "Govern", "ID": "Identify", "PR": "Protect", "DE": "Detect", "RS": "Respond", "RC": "Recover"}
SEVERITY_LEVELS = ("high", "medium", "none")


def coverage(assessment_rows):
    """Earned weight, total weight and coverage percent (earned ÷ total), unrounded."""
    earned = sum(row["score"] * row["weight"] for row in assessment_rows)
    total = sum(row["weight"] for row in assessment_rows)
    return {"earned": earned, "total": total, "percent": earned / total * 100 if total else 0.0}


def coverage_by_group(assessment_rows):
    """`coverage` for each CSF Function that has rows, in the framework's order."""
    groups = []
    for code, name in GROUPS.items():
        rows = [row for row in assessment_rows if row["csf_subcategory_id"].startswith(f"{code}.")]
        if rows:
            groups.append({"group": name, **coverage(rows)})
    return groups


def severity_counts(heatmap_rows):
    """How many heatmap rows have each severity."""
    return {level: sum(1 for row in heatmap_rows if row["severity"] == level) for level in SEVERITY_LEVELS}
