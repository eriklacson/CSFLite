"""Mock content for the Step 4 prototype screens (plan phase4-web-interface, "The mock pieces").

This is a build aid, not a deliverable. Each feature step deletes one piece, and T-60 deletes the file.
It holds no reference data: every subcategory, question and weight comes from `csf_lookup.csv` (CO-7).
The mock computes no score (CO-3).
"""

# Yes / Partial / No and Next are inert, so nothing is saved. Removed by T-46.
MOCK_FORMS = True

# The placeholder shown for every figure on the Results screen. Removed by T-54.
MOCK_RESULTS = "—"

# The two export buttons are disabled. Removed by T-58.
MOCK_EXPORTS = True
