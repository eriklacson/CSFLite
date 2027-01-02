---
reviewed: branch feat/phase4-web-interface against origin/master, Step 7 of plan phase4-web-interface (T-48 to T-56, scoring and results)
reviewer: architecture
verdict: findings
findings_count: 7
date: 2026-12-30
review_file: docs/specs/checks/CHK-0019-phase4-step7-review.md
---

# Review: Step 7, scoring and results

The verdict is findings, all severity flag; the most important is F-1, because the scoring call now lives in a new module while the written rules say the view does that work.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Fixed | The scoring call is in a new `scoring.py`, but CO-3, CO-6 and the design name the view |
| F-2 | standard_violation | flag | Fixed | Step 4 smoke assertions were removed, and no override is recorded |
| F-3 | standard_violation | flag | Fixed | `schema.md` and install statuses were updated outside the step's tasks, with no override for Step 7 |
| F-4 | standard_violation | flag | Fixed | The `standards.md` header still says the app is built up to step 6 |
| F-5 | unstandardized_pattern | flag | Fixed | No rule says what Results shows when all 25 are answered but there is no Result |
| F-6 | standard_violation | flag | Fixed | ADR-0013 says `report_helpers.py` does not weight, but `coverage()` multiplies score by weight |
| F-7 | unstandardized_pattern | flag | Fixed | The exports will depend on the database keeping JSON key order, and no rule says so |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/scoring.py` (whole file). `csflite/assessments/views.py`, `_complete()`. Plan task T-52.
- Decision: A new module sits between the views and `tools/assess_helpers.py`. It sorts the rows, takes names from the lookup, calls the two scoring functions and saves the Result. `views.py` calls `score()` and does not import `assess_helpers`.
- Rule checked: CO-3 in `docs/specs/standards.md` says "Views MUST import and call it in-process" and bans "a service wrapper". CO-6 says "the view MUST sort rows". Design §5 says "no service abstraction. The view imports the module". The code has no HTTP boundary and no second scoring implementation. No rule says whether a shared helper module counts as part of the view.
- Why it matters: The Step 10 import also needs to score, so this is likely to become the pattern. Read literally, CO-3 is a MUST rule, and this finding would then be severity block.
- Recommendation: The architect decides whether one shared in-process module is allowed. If yes, say so in CO-3 and CO-6. If no, move the code into the views. Note for Step 10: `score()` builds its rows from the lookup only, so it would drop an unknown ID and never pass it to the scoring guard (CO-5, INV-2).
- Resolution: Fixed in commit 7b29d6f. Architect decision, 2026-12-30.

### F-2 — standard_violation — flag

- Status: Fixed
- Location: `tests/container/smoke.py`, `step_4()`
- Decision: Four Step 4 assertions were removed or replaced. These are the placeholders on Results, the disabled export buttons, the banner in local mode and the banner in public mode. A new "not finished" assertion replaces the first one. The `mocked` list is still defined there.
- Rule checked: `AGENTS.md`, "What you must never change", says "Any check or check result". The T-38 check runs `smoke.py 4`. `standards-gaps.md` §7 records the Step 6 removal of a `step_4()` assertion (CHK-0017 F-2), and has no entry for this one. The T-37 check, which expects the dash placeholders, also no longer holds. The plan also says `smoke.py` "is not a locked test" (CHK-0010 F-7), so the two records point different ways.
- Why it matters: An earlier step's demo now proves less than it did when it was marked done.
- Recommendation: The architect decides whether to accept the edit. If accepted, record it in `standards-gaps.md` §7. Also settle whether `smoke.py` assertions count as checks.
- Resolution: Recorded in `standards-gaps.md` section 7 (commit 7b29d6f). Architect decision, 2026-12-30.

### F-3 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/schema.md` line 13. `docs/specs/standards.md`, rows CO-3, CO-6, INV-7, INV-8, INV-21, INV-22, INV-33, INV-34 and the §7 counts.
- Decision: The step updates the `schema.md` build banner and the install statuses.
- Rule checked: `AGENTS.md` allows changes to `docs/` files only as the approved plan lists them. The plan lists `schema.md` for T-39 only. It lists `standards.md` for T-48, but T-48 is "Record decisions". `standards.md` §7 says install status is updated at the end of each step (CHK-0015 F-6). The override in `standards-gaps.md` §7 for this same conflict names Step 6 only.
- Why it matters: The two rules still cannot both be met without a recorded override or a plan change.
- Recommendation: The architect records an override for Step 7, or decides on a standing rule for end-of-step record updates.
- Resolution: Recorded in `standards-gaps.md` section 7 (commit 7b29d6f). Architect decision, 2026-12-30.

### F-4 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md` line 13
- Decision: The header still reads "built up to step 6 (saving answers). Install status is current at the end of step 6." The rows below now describe Step 7. The `date` field in `standards.md`, `standards-gaps.md` and `schema.md` is still 2026-12-29, although each now records 2026-12-30 work or Step 7.
- Rule checked: `standards.md` §7, install status is updated at the end of each step. The header now disagrees with the rows and the code.
- Why it matters: A reader cannot tell which step the statuses are current for.
- Recommendation: Update the header line to step 7, and the dates.
- Resolution: Fixed in commit 7b29d6f. Architect decision, 2026-12-30.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/templates/assessments/unfinished.html`, the branch with no blanks. `views.py`, `_first_unanswered()` and `results()`.
- Decision: If all 25 are answered but no Result exists, the screen says the assessment is not finished. It says all questions are answered and links to the last section. This happens when the last section is saved first.
- Rule checked: INV-33 and F-11 in `standards.md` say the screen links "to the first section with a blank". Neither covers the case with no blank.
- Why it matters: It is a real state in the assessment lifecycle. The behavior is set only by the code and one test.
- Recommendation: The architect confirms the behavior and adds one sentence to INV-33 or F-11.
- Resolution: Fixed in commit 7b29d6f. Architect decision, 2026-12-30.

### F-6 — standard_violation — flag

- Status: Fixed
- Location: `tools/report_helpers.py`, `coverage()`
- Decision: Earned weight is computed as `score * weight` for each row, then summed.
- Rule checked: ADR-0013 says the module "sums raw, unformatted values" and "does not score, weight or round a response". Plan T-53 asks for "earned weight ÷ total weight". The rows hold `score × weight` only as a rounded string (`assessment_score`), so the code multiplies again.
- Why it matters: The record and the code disagree in wording. ADR-0013 also asks reviewers to check that this module only sums. I do not read this as a second scoring implementation, because it takes `score` and `weight` as `assess_helpers.py` returned them.
- Recommendation: The architect confirms the multiplication is reporting, and amends the ADR-0013 or CO-3 wording to allow it.
- Resolution: Fixed in commit 7b29d6f. Architect decision, 2026-12-30.

### F-7 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/models.py`, `Result.assessment_json` and `heatmap_json`. `tests/web/test_result_model.py`, `test_json_keeps_the_column_order`.
- Decision: The scored rows are stored as JSON objects. `write_to_csv()` takes the CSV columns from the key order of the first row. So the Step 8 exports will depend on the database returning keys in the order saved.
- Rule checked: No rule covers this. INV-9 requires byte-identical exports, and CO-13 requires `write_to_csv()`. SQLite keeps the order. PostgreSQL, planned for Phase 7 (ADR-0011), does not keep key order in the `jsonb` type that Django uses for `JSONField`.
- Why it matters: Past Results cannot be rewritten (INV-8), and a move to PostgreSQL could change their export column order.
- Recommendation: The architect decides where column order is fixed, for example in the export code in Step 8 or in the stored layout. Record it before Phase 7.
- Resolution: Fixed in commit 7b29d6f. Architect decision, 2026-12-30.

## What was checked

- CO-2: passes. The new model, migration, module and template are inside `csflite/assessments/`.
- CO-3: no HTTP boundary, no scoring in the browser, no second scoring implementation. See F-1 and F-6.
- CO-4: `tools/assess_helpers.py` is not in the diff. I did not run the baseline diff command.
- CO-6: rows are sorted by ID, descending, and names come from the lookup. See F-1 for where this happens.
- CO-7: passes. The digest is taken from the bytes loaded at boot, and no reference data is stored as a model. The group names in `report_helpers.py` follow the ID prefix. The boot check in `lookup.py` already requires that prefix to match `csf_function` (ADR-0004).
- CO-10: passes. `tools/report_helpers.py` has `tests/test_report_helpers.py`, and the web tests are in `tests/web/`.
- CO-14: passes. `Result` comes with migration `0004_result.py`.
- CO-16, CO-18, CO-20: passes. The diff adds no script, dependency, job or environment variable.
- INV-1 and INV-7: passes. With any blank or missing row, no Result is written and nothing is counted as No.
- INV-8: passes. `save()`, `update()`, `bulk_update()` and `bulk_create()` are refused, the digest is stored, and the screen reads only the saved Result.
- INV-17: passes. No new route. A test checks Results with no session in public mode.
- INV-21, INV-22, INV-34: passes. UUID key, UTC time, cascade from Assessment, and no tenancy field.
- INV-29: passes. The new screen text makes no compliance claim.
- INV-33: completion, reopening, no new Result for an unchanged walk-through, and keeping old Results match the rule. See F-5 for the case it does not cover.
- F-11 and G-19: the code matches the recorded decision. I cannot check the architect's approval beyond the record.
- G-3: already marked resolved, and the model allows many Results, newest first.
- `standards.md` §4: no new log or print of answers, notes or names in the diff. A canary test covers notes and response values during scoring.
- `standards.md` §7 counts: the installed and in-part totals agree with the lists. The failure-mode count of 8 of 12 is correct.
- `schema.md` M-5: the fields and ordering match the model.
- Design §6 and §16: the Results figures are present, and a covered control shows as `none`.
- Plan file: only the status column of T-48 to T-56 changed in the diff (P-2).
- P-12: this review is the Step 7 record once saved.
- Not checked: I ran no tests, smoke steps or commands. I did not run the T-48 to T-56 checks.
