---
reviewed: branch feat/phase4-web-interface, Step 8 diff against origin/master (/tmp/step8.diff), plan phase4-web-interface tasks T-57 to T-61
reviewer: architecture
verdict: findings
findings_count: 4
date: 2026-12-30
review_file: docs/specs/checks/CHK-0020-phase4-step8-review.md
---

# Review: Step 8, CSV exports, parity gate and mock removal

The verdict is findings, and the most important one is that an old locked test now fails, so the change cannot pass CI (the automated checks on a pull request) as it stands.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | invariant_violation | block | Fixed | `test_start_over_and_the_disabled_exports` fails, so pytest cannot pass |
| F-2 | missing_required_element | flag | Fixed | `standards.md` install status is not updated for step 8 |
| F-3 | standard_violation | flag | Fixed | T-61 code is written before T-60 is done |
| F-4 | unstandardized_pattern | flag | Fixed | No rule says what an export returns when there is no Result |

## Findings

### F-1 — invariant_violation — block

- Status: Fixed
- Location: `tests/web/test_results_page.py:250-258`, plan tasks T-58 and T-60
- Decision: The export buttons became links. The step 7 test still expects two disabled buttons (line 256).
- Rule checked: INV-24 in `docs/specs/standards.md`. A change MUST pass Black, Ruff, Bandit and pytest in CI before merge. The T-60 check also runs all of `tests/web`.
- Why it matters: The change cannot merge. T-60 cannot be marked done, and T-61 depends on T-60. The test is locked, so only the architect can allow an edit.
- Recommendation: The architect decides whether to edit the test. If yes, change only what contradicts step 8, which is the disabled button assertion and possibly the test name. Keep the other three assertions. Record the override in `standards-gaps.md` §7, as earlier locked test edits were. `test_exports.py::test_results_links_to_both_exports` already covers the new links.
- Resolution: Fixed in commit 386be05. Architect decision, 2026-12-30.

### F-2 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/standards.md`: header note, CO-3, CO-6, CO-9, CO-13, INV-9, INV-17 and §7
- Decision: Step 8 builds the exports but changes no record. CO-9 and CO-13 still say `unbuilt`. INV-9 says the web extension is unbuilt. CO-3 and CO-6 say the exports are built in step 8. INV-17's list of tests does not include `tests/web/test_exports.py`. The header says the application is built up to step 7.
- Rule checked: `docs/specs/standards.md` §7. Install status is updated at the end of each step, for every row.
- Why it matters: The record would say that controls now in place do not exist. No step 8 task may edit `docs/`. The override in `standards-gaps.md` §7 for this same problem covers step 7 only. CHK-0019 F-3 raised it then.
- Recommendation: The architect decides whether to allow the record update for step 8 and record that override. A standing rule would stop this coming back each step.
- Resolution: Fixed in commit e6bdc74. Architect decision, 2026-12-30.

### F-3 — standard_violation — flag

- Status: Fixed
- Location: `tests/container/smoke.py` `step_8()`, plan tasks T-60 and T-61
- Decision: The T-61 smoke step is in the diff while T-60 is still `todo`.
- Rule checked: `AGENTS.md`, Execution Loop, IMPLEMENT stage: work through the tasks in order. The plan also lists T-61 as depending on T-60.
- Why it matters: T-61 cannot be shown done until T-60 is. Any change from the F-1 decision comes before it.
- Recommendation: Resolve F-1, mark T-60 done through `mark-done.sh`, then run and mark T-61.
- Resolution: T-60 was marked done before T-61 (commits ea293c6 and e4f91ea), merged in PR #111.

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/views.py:322-329`, `export()`
- Decision: An export of an assessment with no saved Result returns HTTP 404. A reopened assessment exports its older, newest saved Result.
- Rule checked: INV-33 and F-11 in `docs/specs/standards.md` cover the Results screen. Design §13 names the export route. No rule covers what the export route returns with no Result. The second behavior matches what INV-33 says the screen shows.
- Why it matters: The choice is tested but not written down.
- Recommendation: The architect accepts the 404 or names another behavior. If accepted, add it to F-11 or INV-33.
- Resolution: Fixed in commit e6bdc74. Architect decision, 2026-12-30.

## What was checked

This review read the diff, the code and the records. It ran no tests, lint, security scan or smoke step. The F-1 failure was confirmed by reading the test against the new template.

- CO-3, CO-4: passed. The export reads the saved Result and does not score. `tools/assess_helpers.py` is not in the diff.
- INV-8, INV-33: passed. The export uses the newest Result and writes nothing.
- CO-9: passed. Both file names match, and the download is an attachment.
- CO-13: passed. `write_to_csv()` writes both files, and the column order is fixed in code.
- INV-9: passed by reading. `test_web_golden_pipeline.py` compares bytes with the golden files. The column lists hold no notes or evidence.
- INV-17: passed. The route is not exempt from the login, and both file names are tested with no session.
- INV-19: not applicable. The route accepts only safe (read-only) methods.
- INV-29: passed. The export adds no compliance claim in code.
- §4 logging: passed. The export code logs no response values, notes or names.
- CO-1, F-10: passed. The temporary file is removed after it is read. Design §8 and §11 allow it.
- CO-2, CO-10: passed. The code is in `csflite/`, and the new tests are in `tests/web/`.
- CO-12, CO-16, CO-18, CO-20: passed. The diff adds no dependency, JavaScript, background job or environment variable.
- Route: matches design §13, `/assessments/<id>/export/<artifact>.csv`. `routes.md` is not written yet.
- Mock removal (T-60): `mock.py` and the banner are gone. A search of `csflite/` finds no "mock" or "Prototype content" in source files. Only an old compiled cache file has the name.
- Plan file: the diff changes only the status column, for T-57 to T-59.
- Smoke step 8: it compares both downloads with the golden files in local and public mode. CI runs only smoke steps 2 and 3. No rule or task requires step 8 there, so this is not a finding.
- Records read: `standards.md`, `standards-gaps.md`, design (export and route sections), the plan's check script, `harness/rules.md`, `AGENTS.md`. No open gap is treated as settled.
