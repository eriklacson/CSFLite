---
reviewed: branch feat/phase4-web-interface, commit 9a42321 (Step 10 CSV import, tasks T-71 to T-75)
reviewer: architecture
verdict: findings
findings_count: 2
date: 2026-12-31
review_file: docs/specs/checks/CHK-0022-phase4-step10-review.md
---

# Review: Phase 4 Step 10, CSV import

The verdict is findings: I found no broken invariant, and the main finding (F-1) is that `standards.md` still says the import is not built.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | standard_violation | flag | Fixed | `standards.md` install status was not updated for Step 10 |
| F-2 | unstandardized_pattern | flag | Fixed | The import rejects files for reasons that no rule or contract states |

## Findings

### F-1 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md`: header, the rows below, and §7. `docs/specs/schema.md`, the `label` row.
- Decision: The import is built, but the records still describe it as coming.
  - The header says the app is built up to step 9.
  - CO-5, INV-1, INV-35 and INV-36 say the import is built in step 10.
  - INV-2 says "Import test unbuilt".
  - INV-33 still gives a "mechanism proposed" for the import.
  - INV-17, INV-19 and the §4 "PII in logs" row do not name the new import tests.
  - The `label` row in `schema.md` says "the import in step 10".
- Rule checked: `standards.md` §7: "Install status is updated at the end of each step, for every row." No Step 10 task covers this edit. The recorded override for Step 9 in `standards-gaps.md` §7 covers that step only.
- Why it matters: The record says controls that now exist do not. CHK-0019, CHK-0020 and CHK-0021 raised the same problem.
- Recommendation: Allow the record update for Step 10 and record the override. A standing rule would stop this coming back.
- Resolution: Fixed in commit 2c3bd26. Architect decision, 2026-12-31.

### F-2 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/forms.py`, `ImportForm.clean_file()`.
- Decision: The import makes these choices about the file.
  - Only UTF-8 is accepted, with or without a byte order mark (a hidden mark that Excel puts at the start of a file).
  - A row with no subcategory ID rejects the whole file. This includes a row that holds only commas.
  - A row with more values than the header rejects the whole file.
- Rule checked: No rule covers this. Spec brief §3 sets the columns and the response values, and the code matches it. Design §14 says the import uses the same rules as the web form: all 25 once, and exact responses. INV-2, INV-36 and the §6 size limit cover the other checks. None of these states the encoding or how a malformed row is treated.
- Why it matters: The operator's file can be refused for a reason that is not written down. These choices become the input format without anyone having decided it.
- Recommendation: Accept these and add them to design §14 or the brief §3 input contract, or say what should happen instead.
- Resolution: Fixed in commit 2c3bd26. Architect decision, 2026-12-31.

## What was checked

I read the changed files on disk and the records. I had no way to run commands. So I did not see the diff, did not confirm the commit, and ran no tests, lint, security scan or smoke step. I could not confirm that only the status column of the plan changed. `standards.md` has no section titled "Review checklist".

- INV-1: passes. A response must be exactly `Yes`, `Partial` or `No`. Nothing is trimmed or defaulted.
- INV-2 and F-7: pass. Missing and repeated IDs are named. An unknown ID is rejected by the scoring guard. The assessment, responses and Result are written in one transaction. A test forces failures and finds no rows left.
- INV-4: passes. Responses are written through `save()`.
- INV-8 and INV-33: pass. The import is saved as `completed`, with `completed_at` and one Result.
- INV-9 and SC-2: pass by reading. `test_web_import.py` compares both exports byte for byte with the golden files.
- INV-17 and INV-19: pass. The new route has no login exemption. There are tests for no session and for a missing CSRF token.
- INV-34: passes. No model changed in the files listed.
- INV-35 and INV-36: pass. The name and the note length are checked in `ImportForm`, which the import view runs. A rejected file creates no assessment, and a long note is named by subcategory.
- CO-3 and CO-6: pass. `check_known()` sits in the shared scoring module, calls `assess_helpers.py` unchanged and keeps no output. It holds no scoring logic. The saved Result comes from `score()`, which sorts the rows and takes names from the lookup.
- CO-5: passes. File checks are in the Django form. The unknown-ID check stays in the scoring layer.
- CO-2 and CO-10: pass. The code is in `csflite/`, the tests are in `tests/web/`, and no test file name repeats one in `tests/`.
- CO-14 and CO-16: pass. No schema change in the listed files. The template adds no JavaScript.
- Standards §4 and §6: pass. I found no new log call. The unknown-ID message is shown to the sender only. The import limit is 1 MB.
- Design §13 and §14: the route `/assessments/import` matches. Notes are kept, and names come from the lookup.
- `csv.field_size_limit()` is now set for the whole process. It is tied to the 1 MB file limit. I did not treat it as a finding.
- CI runs smoke steps 2 and 3 only. No rule requires step 10 there.
