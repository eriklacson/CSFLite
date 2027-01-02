---
reviewed: branch feat/phase4-web-interface against origin/master, as the diff at /tmp/step6.diff, plan phase4-web-interface Step 6, tasks T-44 to T-47
reviewer: architecture
verdict: findings
findings_count: 5
date: 2026-12-29
review_file: docs/specs/checks/CHK-0017-phase4-step6-review.md
---

# Review: Phase 4 Step 6, saving answers

The verdict is findings, and all five are severity flag. The most important is F-1. Standards §7 says install status is updated at the end of each step. This step builds the mechanisms for INV-1, INV-4, INV-21, INV-22, INV-33 and INV-34 on Response, but no record was updated. The plan also gives Step 6 no task that may edit `docs/`.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | standard_violation | flag | Fixed | Install status and `schema.md` are not updated for Step 6, and no Step 6 task may edit them |
| F-2 | standard_violation | flag | Fixed | A locked smoke assertion (step 4, "section n has no POST form") was deleted, and no override is recorded |
| F-3 | unstandardized_pattern | flag | Fixed | INV-33's "saved change" is read as "any saved section", and reopening clears `completed_at`. No rule says either |
| F-4 | unstandardized_pattern | flag | Fixed | `Response.save()` runs `full_clean()` on every save. This puts INV-4 in the model layer, a pattern no rule sets |
| F-5 | unstandardized_pattern | flag | Fixed | Notes have no length limit. INV-35 set a limit for the other confidential free text |

## Findings

### F-1 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md`: INV-1 (line 79, "Form test unbuilt"), INV-4 (line 82, `unbuilt`, "*mechanism proposed*"), INV-21 (line 124, "Response, Evidence and Result unbuilt"), INV-22 (line 125, `unbuilt`), INV-33 (line 127, "the rest is built in steps 6, 7 and 10"), INV-34 (line 128, "Later models unbuilt"), INV-19 (line 113, its list of CSRF refusal tests), the §4 "PII in logs" row, and the §7 counts. Also the header on line 13 ("built up to step 5"), and the `docs/specs/schema.md` line 13 banner ("M-2 Assessment is built ... The rest is not built yet").
- Decision: Step 6 adds the Response model (M-3) and its tests. The tests cover a UUID key, cascade on delete, no tenancy fields, unknown IDs refused, exact values only, the section form, the CSRF refusal on the section POST, and canary notes kept out of the logs. No `docs/` file changed.
- Rule checked: Standards §7, the "Install status: installed" row, says "Install status is updated at the end of each step, for every row (architect 2026-12-29, CHK-0015 F-6, CHK-0016 F-1)". It has no rule ID or strength word. The plan's "Files this plan changes outside code" table lists no Step 6 task for `standards.md` or `schema.md`. The next listed task is T-48 in Step 7, and its acceptance says "No other `docs/` file changed". The reviewer instructions also say to report a record that disagrees with the code.
- Why it matters: The records now say Response is not built and INV-4 has no mechanism. The code and tests say otherwise. The architect's per-step update rule and the approved plan's file list cannot both be met for this step.
- Recommendation: The architect decides how the Step 6 install-status update is made, for example as a recorded review fix (the standards-gaps §7 precedent, CHK-0016 F-6) or under a later listed task. The architect also decides whether the plan's file list should allow a per-step records update from now on.
- Resolution: Recorded in `standards-gaps.md` section 7 (commit 0aa55b5). Architect decision, 2026-12-29.

### F-2 — standard_violation — flag

- Status: Fixed
- Location: `tests/container/smoke.py` `step_4()`, diff lines 446 to 459. The line `check(not re.search(r"(?i)method=.?post", body), f"section {n} has no POST form")` was deleted.
- Decision: The T-47 commit deleted a Step 4 smoke assertion, because the section screens now post. The plan check for T-36 (`phase4-web-interface.check.sh` line 631) has the same refusal. It was not changed, and if run again it would now fail. It already failed after T-42, because it uses a random assessment ID.
- Rule checked: P-3 in `harness/rules.md` says a task's tests do not change after their hash is taken (install status unbuilt). `AGENTS.md`, "Tasks" and "What you must never change", says tests are locked once written. `docs/specs/standards-gaps.md` §7 "Recorded overrides" is where the architect recorded the Step 5 edit of locked tests (CHK-0015 F-2). That Step 5 entry says "No assertion changed". This edit removes an assertion, and §7 has no entry for it.
- Why it matters: This is the first locked-test edit that weakens a check rather than adapting it. If it is not recorded, it looks the same as a rule break, and it leaves a precedent that cannot be seen.
- Recommendation: The architect decides whether to accept the edit. If accepted, record it in standards-gaps §7 like the Step 5 entry, and name the removed assertion. Also decide whether to note that the T-36 check no longer holds against the current code.
- Resolution: Recorded in `standards-gaps.md` section 7 (commit 0aa55b5). Architect decision, 2026-12-29.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/views.py` `_save()`, diff lines 396 to 413.
- Decision: Two choices are made here.
  - Any valid section POST sets the status to `in_progress`, even when every submitted value equals what is already saved. So pressing Next through a completed assessment without changing anything reopens it.
  - Reopening sets `completed_at` to empty.
- Rule checked: INV-33 in `standards.md` says "a saved change MUST set it back to `in_progress`". It does not say whether an unchanged re-save counts as a change. It says nothing about `completed_at` on reopen. Schema M-2 says `completed_at` is "Empty until completed", which does not settle the reopen case. No rule covers either choice.
- Why it matters: Step 7 writes a new Result when the last section is finished again (INV-33). With this reading, walking through a finished assessment without changing anything reopens it and leads to a new Result. Clearing `completed_at` loses when the assessment was first finished, although the earlier Results keep their own timestamps.
- Recommendation: Before Step 7 builds completion, the architect decides whether "saved change" means any save or only a changed value, and whether `completed_at` is cleared or kept on reopen. Record the decision in INV-33.
- Resolution: Fixed in commit 79ab960. Architect decision, 2026-12-29.

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/models.py` `_known_subcategory()` and `Response.save()`, diff lines 133 to 171. The migration `0002_response.py` references the validator.
- Decision: INV-4 is enforced by a field validator that reads `get_lookup()`. `save()` is overridden so that every save runs `full_clean()`. A queryset `update()` or `bulk_create()` skips this check. The database constraint covers `response` but not `csf_subcategory_id`.
- Rule checked: INV-4 in `standards.md` says the ID MUST be validated against `csf_lookup.csv` "by the application", but not where. CO-5 says intake validation MUST live in the Django form and the import view, and the unknown-subcategory check MUST stay in the scoring layer. Design §14 (line 340) says "The unknown-ID check lives in the scoring layer, not in intake". The model layer is neither intake nor scoring.
  - Today this does not break CO-5. The scoring guard is unchanged (CO-4), and design §14 scores an import before it saves anything.
  - No rule covers model-layer validation, or overriding `save()` to run `full_clean()`. `Assessment` does not do this.
- Why it matters: This is the first model with save-time validation. Evidence and Result will follow whatever pattern is set here. Writes that skip `save()` also skip INV-4.
- Recommendation: The architect decides whether model-layer validation through `save()` is the pattern for Phase 4 models. If so, record it, for example in INV-4's mechanism column. Also decide whether bulk writes, such as the Step 10 import, must go through `save()`.
- Resolution: Fixed in commit 0aa55b5. Architect decision, 2026-12-29.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/forms.py` `SectionForm`, the `notes-<id>` fields (`forms.CharField(required=False, strip=False)`). `csflite/assessments/models.py` `Response.notes` (`TextField`).
- Decision: Notes have no maximum length. The only limit is Django's default request-body limit of 2.5 MB (`DATA_UPLOAD_MAX_MEMORY_SIZE`, standards §6).
- Rule checked: INV-35 set a 1-to-200-character limit on the organization name, because "the name is confidential data, and no rule limited its size". It said the Scope form "sets the pattern for step 6". Schema M-3 marks notes as sensitive and gives no length. Standards §6 limits the import CSV to 1 MB but not a single note. No rule covers note length.
- Why it matters: Notes are the largest free-text field that holds confidential data. The step 10 import carries notes, and its 1 MB cap is per file, not per note. So the web form and the import could end up with different limits.
- Recommendation: The architect decides whether notes need a length limit across every route, as INV-35 did for the name, or are deliberately unbounded within §6.
- Resolution: Fixed in commit 79ab960. Architect decision, 2026-12-29.

## What was checked

- Limitation: I read the diff at `/tmp/step6.diff` and the files on disk. I did not run git commands or the checks. The caller reports that T-44 to T-47, the full pytest suite, Black, Ruff, Bandit, gate-docs and gate-baseline pass.
- The standards record has no section titled "Review checklist", so no checklist was run.
- Schema M-3: passes. The fields are exactly `id`, `assessment`, `csf_subcategory_id`, `response` (nullable, Yes/Partial/No), `notes` and `updated_at`. It is unique on (assessment, csf_subcategory_id), and the cascade matches. `test_fields_match_schema_m3` pins this. The database check constraint matches the schema's value constraint.
- INV-1: passes. The form allows only `Yes`, `Partial` and `No`, case-sensitive, with every answer required. A blank or wrong value blocks Next and saves nothing. Nothing is checked by default. The model and the database also refuse wrong values. Tested, including "yes", "YES", "Maybe", "N/A" and blank.
- F-6 (unanswered or invalid response, fail-closed): passes. A blocked POST returns 200 with an error, keeps the typed answers and notes on screen, saves nothing and leaves the status alone.
- INV-4: passes, with the placement noted in F-4. Unknown IDs are refused by the model, and the form reads only the section's own lookup IDs.
- CO-5 and design §14: pass for this step. Intake validation is in a Django form (`SectionForm`). The scoring guard is not touched. See F-4 for the model-layer check.
- CO-4: passes. `tools/assess_helpers.py` is not in the diff, and gate-baseline passed, per the caller.
- CO-3: passes. No score is computed. Progress is a count of saved answers, not scoring.
- CO-7: passes. The questions and IDs come from `get_lookup()`. Response stores only the ID.
- CO-14: passes. Migration `0002_response.py` matches the model. Smoke step 6 checks that `migrate` applies it.
- CO-2 and CO-10: pass. The code is in `csflite/assessments/`. The tests are in `tests/web/` with names that do not repeat `tools/` test names.
- CO-16: passes. No JavaScript was added. The progress bar is an inline width.
- INV-17: passes. The section POST with no session in public mode redirects to `/login` and saves nothing, in pytest and in smoke step 6.
- INV-19: passes. The form has `{% csrf_token %}`. A POST without the token gets 403 and saves nothing.
- INV-21: passes for Response. It has a UUID primary key and a timezone-aware `updated_at`. Tested.
- INV-22: passes for Assessment to Response. Cascade delete is tested. Evidence is Step 9.
- INV-25: passes. Migrations run only as an explicit command in smoke.
- INV-33: passes for the Step 6 transitions (draft to in_progress on the first save, and completed back to in_progress), with the reading noted in F-3. A blocked POST leaves the status unchanged.
- INV-34: passes. Response has no tenancy fields. Tested.
- Standards §4 (no response values or notes in logs): passes. Canary notes and the values Yes, Partial and No are checked against captured logs in pytest, and against container logs in smoke step 6. The views add no logging.
- Standards §6 (the list at `/` is newest first, with no pagination): passes. The `annotate()` call keeps `Meta.ordering`.
- Design §13: passes. `/assessments/<id>/section/<n>` now takes POST, as the table says ("Responses, notes, and evidence uploads post here"). The URL shape is unchanged. Unknown assessment and section numbers return 404 on POST.
- Plan "The mock pieces" and T-46 acceptance: passes. `MOCK_FORMS` is gone from `mock.py` and the views. `MOCK_RESULTS` and `MOCK_EXPORTS` remain. The section screens no longer show the prototype banner. The Results screen still does.
- P-2: passes. The only plan change is the status column for T-44 to T-47, from `todo` to `done`.
- P-3 and the standards-gaps §7 overrides: checked (F-2).
- The plan's "Files this plan changes outside code" table: no `docs/` file changed, which matches the table. The conflict with standards §7 is F-1.
- Records read: `harness/reviewers/architecture.reviewer.md`, `AGENTS.md`, `harness/rules.md`, `docs/specs/standards.md`, `docs/specs/standards-gaps.md` §6 and §7, `docs/specs/schema.md` M-2 and M-3, `docs/specs/phase-4/phase-4-web-interface.md` §13 and §14, the plan's Step 6 section and task rows, `phase4-web-interface.check.sh` for T-36, CHK-0015 and CHK-0016, and the list of `docs/specs/checks/` to number this review.
