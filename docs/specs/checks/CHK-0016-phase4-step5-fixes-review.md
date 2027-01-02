---
reviewed: branch feat/phase4-web-interface, commits eeb4dca and 0724780 on top of master f631213 (fixes after CHK-0015), read as working-tree files
reviewer: architecture
verdict: findings
findings_count: 6
date: 2026-12-29
review_file: docs/specs/checks/CHK-0016-phase4-step5-fixes-review.md
---

# Review: Phase 4 Step 5 fixes after CHK-0015

Verdict: findings, all of severity flag. The fixes carry out all eight of the architect's CHK-0015 decisions. The most important finding is F-1: §7 now says install status is updated at the end of each step, but several invariants whose tests already exist are still marked `unbuilt`.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Fixed | The new "updated at the end of each step" practice was applied only to INV-21, INV-33 and INV-34. INV-17, INV-19 and others have tests but stay `unbuilt`. The standards header still says nothing is built |
| F-2 | unstandardized_pattern | flag | Fixed | ADR-0009 line 58 ("row-level security ... with no schema change") is not marked superseded. `schema.md` now says the opposite |
| F-3 | unstandardized_pattern | flag | Fixed | The G-3 row adds a reading of scope D-4 that the architect's decision does not contain |
| F-4 | unstandardized_pattern | flag | Fixed | Some counts still do not match their tables: "Source open items referenced 14" in the gaps file, and "most only in part" in standards §7 |
| F-5 | unstandardized_pattern | flag | Fixed | The 200-character limit covers the Scope screen only. `schema.md` states it as a constraint on the `label` column, but the import route will also create assessments |
| F-6 | unstandardized_pattern | flag | Fixed | `forms.py` and `tests/web/test_scope_form.py` were added outside any plan task, with no check and no P-4 link |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md` §7, the "Install status: installed" row (line 222). The rows for INV-17 (line 111), INV-19 (line 113) and CO-2 (line 47). Header line 13.
- Decision: §7 now says "Install status is updated at the end of each step (architect 2026-12-29, CHK-0015 F-6)". The fix updated INV-21, INV-34 and INV-33, as the decision listed.
- Rule checked: The CHK-0015 F-6 decision, now written in §7. It conflicts with the code in these places:
  - INV-17 is still `unbuilt` with "*mechanism proposed*". Tests for it exist: `tests/web/test_assessment_pages.py` lines 190 to 206, `test_login.py` line 50, and `test_static.py`.
  - INV-19 is still `unbuilt`, and its proposed mechanism is "settings test". That test exists: `test_login.py::test_csrf_middleware_is_on`. There are also CSRF refusal tests in `test_login.py`, `test_logout.py` and `test_assessment_pages.py::test_scope_post_needs_a_csrf_token`.
  - CO-2's mechanism is a plan check. That check passed in earlier steps, but CO-2 is still `unbuilt`.
  - INV-30, INV-31, INV-32 and the §6 login limit are probably in the same state, judging by `test_https.py` and `test_login.py`. I did not check each one against its proposed mechanism.
  - Header line 13 still says "The Phase 4 web application is not built yet". `schema.md` line 13 was updated to match the code.
- Why it matters: §7 now states a per-step practice. A reader expects every row to be current, but the installed count of 18 is too low.
- Recommendation: The architect decides whether the practice applies only from step 5 onward or to every row now. If it applies to every row, update the rows above and the header line, then recount §7.
- Resolution: Fixed in commit e263177. Architect decision, 2026-12-29.

### F-2 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/adr/ADR-0009-tenant-ready-data-model.md` line 58. `docs/specs/schema.md` line 255.
- Decision: Lines 25, 35, 44, 57, 64 and 91 are marked superseded by amendment 1. Line 58 is not marked: "Postgres row-level security can be switched on later with no schema change."
- Rule checked: The CHK-0015 F-5 decision ("mark outdated ADR-0009 lines as replaced by amendment 1"). CHK-0015 F-5 named lines 57 to 58. Row-level security means database rules that limit which rows each tenant can read. `schema.md` line 255 now says it "needs the MT migration that adds `organization_id`". That is a schema change, so the unmarked ADR line contradicts the amended schema. ADR-0009 lines 29 and 38 carry other markers, and these were checked.
- Why it matters: A reader of the ADR alone still gets the old claim.
- Recommendation: Add the same superseded marker to line 58.
- Resolution: Fixed in commit e263177. Architect decision, 2026-12-29.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards-gaps.md` G-3 row (line 30).
- Decision: The row adds: "Scope §4 D-4 reads as one Result and is not amended; read it as one snapshot each time an assessment is finished."
- Rule checked: The architect's CHK-0015 F-1 decision says "G-12 also settles G-3 (many Results, old ones kept), mark G-3 resolved and cite it in INV-33 and INV-8". All three parts are done. The decision does not say how to read scope D-4. CHK-0015 F-1 left that question to the architect. The reviewer instructions say a new claim in a record needs a written rule, a decision record, or code behind it.
- Why it matters: The gaps file now tells readers how to read a scope clause. The architect has not decided that reading.
- Recommendation: The architect confirms the reading of D-4, or the sentence is cut to "Scope §4 D-4 is not amended".
- Resolution: Fixed in commit e263177. Architect decision, 2026-12-29.

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards-gaps.md` §6, the "Source open items referenced" row (line 128), and the §4 table (lines 92 to 106). `docs/specs/standards.md` §7 line 222.
- Decision: The CHK-0015 F-4 decision asked for the gap counts to be fixed. The new line "Gaps resolved by the architect 2026-12-29 | 4 (G-1, G-3, G-12, G-22)" is correct. So are the conflict and silent counts. Two counts still do not match their tables:
  - "Source open items referenced: 14". The §4 table has 13 rows: 12 arch items and OI-S3. This may predate these commits.
  - §4 still lists arch OI-3, OI-4 and OI-5 as open items holding rows open. Standards INV-31, INV-32 and §6 call them resolved.
  - Standards §7 says installed is "18, most only in part". By the row statuses, 9 of the 18 are in part and 9 are fully installed.
- Rule checked: No rule ID covers keeping counts consistent. The reviewer instructions require reporting a record that says something no longer true.
- Why it matters: These are small errors, but the counts are the point of the coverage sections.
- Recommendation: Recount the §4 rows, decide whether the resolved OI-3 to OI-5 stay listed, and change "most" to "half".
- Resolution: Fixed in commit e263177. Architect decision, 2026-12-29.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/schema.md` M-2 `label` row (line 75). `docs/specs/standards.md` INV-35 (line 118) and INV-33 (line 127). `csflite/assessments/models.py` line 21.
- Decision: INV-35 limits the name to 1 to 200 characters "on the Scope screen", checked in `ScopeForm`. `schema.md` states the limit as a column constraint: "required. 1 to 200 characters, checked by the Scope form". The model field is still an unlimited `TextField`.
- Rule checked: INV-35 is scoped to `/assessments/new` only. INV-33 says "An import MUST be saved as `completed`", so the import route will also create Assessment rows. Design §14 does not say where an imported assessment's label comes from or how long it may be. No rule covers the label length on that path.
- Why it matters: The schema reads as if every Assessment label is at most 200 characters, but only one of the two routes that create assessments enforces it. This becomes live when step 10 builds the import.
- Recommendation: The architect decides whether the 200-character limit applies to every route that creates an assessment, through the form, the model or the database. If it does, widen INV-35's scope. If it does not, make the schema row say "on the Scope screen".
- Resolution: Fixed in commit e263177. Architect decision, 2026-12-29.

### F-6 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/forms.py` (new), `tests/web/test_scope_form.py` (new), the `assessment_new` view. The plan's task table (T-39 to T-43, all `done`).
- Decision: The CHK-0015 F-7 fix adds new code and a new test file after every Step 5 task was marked done. No plan task names them, and no check script case runs them.
- Rule checked: The architect's F-7 decision asked for this work, so the work itself is authorized. These process rules in `harness/rules.md` do not cover it:
  - P-1: a task is done only when its check passes. This work has no task.
  - P-4 (unbuilt): every task links to its tests. `test_scope_form.py` is linked to no task.
  - `AGENTS.md`, "Tasks": write the tests first and confirm they fail. I could not confirm that `test_scope_form.py` failed before `forms.py` existed.

  The earlier precedent for work outside the plan was plan Amendment 1 and ADR-0014. The CHK-0015 F-2 override is recorded in the new standards-gaps §7. This fix is not recorded there. No rule says how fixes from a step review are tracked.
- Why it matters: Fixes from step reviews will happen at every step. Without a recorded practice, they are gated only by the full pytest run, not by a task check.
- Recommendation: The architect decides how review fixes are tracked: a row in standards-gaps §7, a plan amendment, or a rule in `harness/rules.md` (P-12 is the nearest). Until then, record that F-7's code and test were made at the architect's direction.
- Resolution: Fixed in commit e263177. Architect decision, 2026-12-29.

## What was checked

- Limitation. I had no shell, so I could not read the diffs of eeb4dca, 0724780 or 0761075. I reviewed the working-tree files the caller named. I could not confirm that 0761075 changed no assertion in the 8 locked tests. The current files do carry `@pytest.mark.django_db` on the six named cases, and the two startup tests request `/assessments/new`. I did not run pytest, the gates or smoke. I take the caller's results as given.
- The standards record has no section titled "Review checklist", so no checklist was run.
- CHK-0015 F-1 decision: passes. G-3 is RESOLVED and cites G-12 and INV-33. INV-33 cites G-3 and schema M-5. INV-8 cites "G-3 and G-12, resolved 2026-12-29 (INV-33)". ADR-0009 line 40 ("the latest is current") matches INV-33's "newest Result". The added D-4 reading is F-3.
- CHK-0015 F-2 decision: passes. Standards-gaps §7 is dated, names P-3 and CHK-0015 F-2, and names each test. The six cases plus two startup tests make 8.
- CHK-0015 F-3 decision: passes. The §6 Upload size row now says MUST for 10 files per response, the 1 MB import limit and the upload memory defaults.
- CHK-0015 F-4 decision: passes in part. The tenancy paragraph (standards line 32) now says G-1 is resolved. Both files are at version 0.2, dated 2026-12-29, and cite `schema.md` v0.2. The gaps coverage has a 2026-12-29 line. The remaining counts are F-4.
- CHK-0015 F-5 decision: passes in part. Amendment 1 is present, and six stale lines are marked. Line 58 is F-2. As the decision directs, the ADR README and `AGENTS.md` are left for later tasks. The plan lists `AGENTS.md` under T-79 and T-88.
- CHK-0015 F-6 decision: passes for the rows named. INV-21 and INV-34 are installed. INV-33 is installed in part. The `schema.md` banner is updated. The rows left behind are F-1.
- CHK-0015 F-7 decision: passes. `ScopeForm` is a `forms.Form` with `max_length=200` and `strip=True`. The view creates an assessment only when `is_valid()`. The template input has `maxlength="200"`. INV-35 is approved with a reason, a mechanism and a locus. The tests cover 200 (accepted), 201 (rejected, no row created), padded 200 (accepted after trimming), and blank names (existing `test_scope_rejects_a_blank_name`). CO-5 (validation in the Django form) passes for this route.
- CHK-0015 F-8 decision: passes. `list.html` line 8 keeps "CSFLite is running.". Standards-gaps §7 records the decision.
- Standards §7 counts: 35 invariants (26 derived and 9 approved, the 9 listed correctly). 22 named mechanisms plus 13 proposed, recounted row by row. Locus 35. The installed list of 18 matches the row statuses.
- Standards-gaps §6: 7 conflicts, 1 without an ADR, 16 silent and 2 unverified match the tables.
- Plan file list (plan lines 93 to 110): `standards.md`, `standards-gaps.md`, `schema.md` and ADR-0009 are all listed under T-39. No unlisted `docs/` file was among the files named.
- INV-19 (CSRF on every POST): the Scope form keeps `{% csrf_token %}`. INV-34: the form adds no tenancy field. Standards §4: the view logs nothing about the name.
- Process rules P-1, P-3, P-4 and P-12 in `harness/rules.md`, the `AGENTS.md` "Tasks" and "What you must never change" sections, ADR-0014 as the precedent for recording overrides, and the list of `docs/specs/checks/` to number this review.
