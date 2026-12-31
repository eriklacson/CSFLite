"""The scoring call (design §5; CO-3, CO-6).

Scoring lives only in `tools/assess_helpers.py`. This module builds its input from the saved answers, calls it
unchanged and saves what it returns as one Result. Nothing here computes a score.
"""

from csflite.assessments.lookup import get_lookup, lookup_digest
from csflite.assessments.models import Result
from tools import assess_helpers


class Unfinished(Exception):
    """Fewer than 25 answers, so there is nothing to score (INV-7, G-19, F-11)."""


def _weights():
    # The CLI reads the weight from the CSV as a number. The loaded lookup holds text.
    return [
        {
            "csf_subcategory_id": row["csf_subcategory_id"],
            "weight": float(row["weight"]),
            "recommendation": row["recommendation"],
        }
        for row in get_lookup().rows
    ]


def check_known(rows):
    """Put imported rows to the scoring guard, which raises ValueError for an unknown subcategory (INV-2, CO-5).

    Nothing is kept. Rows with a wrong response are left out: intake has already named them.
    """
    checklist = [
        {key: row[key] for key in ("csf_subcategory_id", "csf_subcategory_name", "response")}
        for row in rows
        if row["response"] in ("Yes", "Partial", "No")
    ]
    assess_helpers.generate_governance_assessement(checklist, _weights())


def score(assessment):
    """Score the saved answers and write one Result. Raises Unfinished, writing nothing, if any is missing."""
    lookup = get_lookup().rows
    answers = dict(assessment.responses.exclude(response=None).values_list("csf_subcategory_id", "response"))
    if any(row["csf_subcategory_id"] not in answers for row in lookup):
        raise Unfinished

    # CO-6: names come from the lookup, and the rows are sorted by ID, descending, as the CLI sorts them.
    checklist = [
        {
            "csf_function": row["csf_function"],
            "csf_subcategory_id": row["csf_subcategory_id"],
            "csf_subcategory_name": row["csf_subcategory_name"],
            "response": answers[row["csf_subcategory_id"]],
        }
        for row in sorted(lookup, key=lambda r: r["csf_subcategory_id"], reverse=True)
    ]
    assessment_rows = assess_helpers.generate_governance_assessement(checklist, _weights())
    return Result.objects.create(
        assessment=assessment,
        assessment_json=assessment_rows,
        heatmap_json=assess_helpers.generate_governance_heatmap(assessment_rows),
        lookup_digest=lookup_digest(),
    )
