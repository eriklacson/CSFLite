---
reviewed: commit range a0b06cd..branch head, as the diff at /tmp/step6-fixes.diff (CHK-0017 fixes for plan phase4-web-interface Step 6)
reviewer: architecture
verdict: findings
findings_count: 4
date: 2026-12-29
review_file: docs/specs/checks/CHK-0018-phase4-step6-fixes-review.md
---

# Review: Phase 4 Step 6 review fixes (CHK-0017)

The verdict is findings: one block and three flags. The most important is F-1. The new INV-36 says the step 10 import checks note length "through the model". CO-5 says intake validation MUST live in the import view, and INV-35, which the architect named as the pattern, puts its import check in the import view.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | standard_violation | block | Fixed | INV-36 puts the import's note-length check in the model, but CO-5 (MUST) says intake validation lives in the import view. INV-35 does it there |
| F-2 | missing_required_element | flag | Fixed | INV-4's new "`update()` and `bulk_create()` MUST NOT write Responses" clause has no enforcement mechanism |
| F-3 | unstandardized_pattern | flag | Fixed | INV-33 as amended does not say whether Next on the last section of an unchanged completed assessment writes a new Result |
| F-4 | missing_required_element | flag | Fixed | Schema M-2 still says `completed_at` is "Empty until completed". The code now also clears it when an assessment is reopened |

## Findings

### F-1 — standard_violation — block

- Status: Fixed
- Location: `docs/specs/standards.md` INV-36 (line 119). The diff, lines 230 and 66 (`NOTES_MAX` comment in `csflite/assessments/models.py`: "so the form and the Step 10 import share it").
- Decision: INV-36 says every route that writes notes MUST check the limit: "the section screens in the Django form (CO-5), and the CSV import (step 10), which saves through the model". So the import route's only stated check is the model validator. INV-36 also says "A rejected note MUST save nothing from that section". An import has no sections.
- Rule checked: CO-5 in `standards.md` says "Intake validation MUST live in the Django form and the import view". INV-35 says the import checks the name "in the import view". The architect's F-5 decision, as the caller reports it, was "like INV-35 does for the name". CHK-0017 F-4 noted that the model layer is neither intake nor scoring. The architect approved model validation for INV-4 "in addition to" the CO-5 check, not in place of it.
- Why it matters: Step 10 will build the import from this text. If the model is the only check, a long note fails only at save time. That error has to be caught inside the transaction, or the import breaks INV-2 ("A rejected import MUST leave no assessment row"). It also loses the per-note error message that intake validation gives.
- Recommendation: The architect decides one of two things. Either the import view checks note length itself, like INV-35, with the model as a second line. Or CO-5 is amended to allow model-layer intake checks. Either way, say what a rejected note means for an import, for example that no assessment row is created and the error names the subcategory.
- Resolution: Fixed in commit 01dfc90. Architect decision, 2026-12-29.

### F-2 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/standards.md` INV-4 (line 82), the enforcement mechanism column.
- Decision: The mechanism adds two new MUST clauses. "Every route, the step 10 import included, MUST write Responses through `save()`." "Queryset `update()` and `bulk_create()` MUST NOT write Responses." The listed tests (`tests/web/test_response_model.py`, `tests/web/test_answers.py`) check the validator. They do not detect a write that skips `save()`.
- Rule checked: The `standards.md` §2 preamble (line 71) says invariants "Each needs a mechanism and a locus, or it is a wish". That line has no strength word, so this is a flag. The architect's F-4 decision covers the `save()` mechanism and the step 10 import. The broader "every route" and the ban on `update()` and `bulk_create()` follow from it, but nothing enforces them.
- Why it matters: A later step could use `bulk_create()` for speed, and no check would fail. INV-4 would then be skipped without anyone seeing it. The row says `installed` without qualification.
- Recommendation: The architect decides whether to add a mechanism, such as a test or reviewer check that finds `Response.objects.update(` or `bulk_create(` in application code, or to mark this clause as *mechanism proposed*.
- Resolution: Fixed in commit 5e0c5b3 and 01dfc90. Architect decision, 2026-12-29.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md` INV-33 (line 128), the CHK-0017 F-3 amendment.
- Decision: The amendment says "Saving a section with nothing changed MUST NOT change the status or `completed_at`". The unamended text still says "Next on the last section with all 25 answered MUST set `completed`, set `completed_at` and write one Result". A completed assessment walked through with nothing changed meets both conditions on its last section.
- Rule checked: INV-33 in `standards.md`. Neither clause says which one wins on that path. CHK-0017 F-3 raised this case ("leads to a new Result"). The amendment fixes the status but does not say anything about the Result.
- Why it matters: Step 7 builds completion next. Read literally, an unchanged walk-through still writes a new Result. That is the outcome F-3 was meant to stop. Step 7 would have to choose a reading itself.
- Recommendation: Before Step 7, the architect states whether Next on the last section of a completed, unchanged assessment writes a Result. Record it in INV-33.
- Resolution: Fixed in commit 01dfc90. Architect decision, 2026-12-29.

### F-4 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/schema.md` M-2, the `completed_at` row (line 78): "Empty until completed".
- Decision: `_save()` in `csflite/assessments/views.py` (lines 214 to 217) sets `completed_at` to `None` when a changed answer or note reopens a completed assessment. INV-33 now requires that. The schema note was not updated. The standards-gaps §7 entry for CHK-0017 F-1 lists only the M-3 banner and the notes limit as `schema.md` edits.
- Rule checked: No rule ID covers this. The reviewer instructions ("What you read", item 6) say to report it when a record and the code disagree.
- Why it matters: A reader of the schema would expect `completed_at` to stay set once an assessment is first finished. The code and INV-33 now clear it on reopen.
- Recommendation: The architect decides whether to change the M-2 note, for example to "Empty until completed. Cleared on reopen (INV-33)", and record it as a review fix in standards-gaps §7.
- Resolution: Fixed in commit 01dfc90. Architect decision, 2026-12-29.

## What was checked

- Limitation: I read the diff at `/tmp/step6-fixes.diff` and the files on disk. I did not run git commands, tests or checks. The caller reports that the full pytest suite, the T-45 and T-46 checks, Black, Ruff, gate-docs and gate-baseline pass, and that 4 of the 7 new tests failed before the code was written.
- The standards record has no section titled "Review checklist", so no checklist was run.
- CHK-0017 F-1 (install status): passes. The header, CO-5, INV-1, INV-4, INV-17, INV-19, INV-21, INV-22, INV-33, INV-34, the §4 "PII in logs" row and the `schema.md` M-3 banner are updated. It is recorded in standards-gaps §7.
- Standards §7 counts: pass. I counted 36 invariant rows. The 28 installed invariants and the 17 "in part" entries match the rows. There are 32 named plus 4 proposed-only mechanisms (INV-12, INV-13, INV-26, INV-29). The 10 installed code conventions match.
- CHK-0017 F-2 (removed smoke assertion): passes. It is recorded in standards-gaps §7. The entry names the removed assertion and says the T-36 check no longer holds. The check is not changed.
- CHK-0017 F-3 in code: passes. `_save()` writes only new or changed rows. Only a change sets `in_progress` and clears `completed_at`. It is tested by `test_an_unchanged_section_leaves_a_completed_assessment_alone`, `test_a_changed_answer_reopens_and_clears_completed_at`, `test_a_changed_note_alone_reopens` and `test_an_unchanged_section_does_not_rewrite_the_rows`. "Finishing again sets it" is Step 7, and the install status says so. See F-3 and F-4 for the records.
- CHK-0017 F-4: passes in code. `Response.save()` is unchanged and still runs `full_clean()`. It is recorded in INV-4's mechanism. See F-2.
- CHK-0017 F-5 / INV-36 in code: passes for the section screens. `SectionForm` notes have `max_length=NOTES_MAX` (10,000). A longer note blocks Next, shows the error, saves nothing and leaves the status as `draft`. The model's `MaxLengthValidator` refuses a longer note on `create()`. Both are tested. The import clause is F-1.
- CO-14: passes. Migration `0003_notes_limit.py` matches the model field change.
- Schema M-3: passes. The notes row now says "At most 10,000 characters (INV-36)". This matches the model.
- CO-4: passes. `tools/assess_helpers.py` is not in the diff, and the caller reports gate-baseline passed.
- CO-2 and CO-10: pass. The code is in `csflite/assessments/`. The new test is in `tests/web/`, and its name does not repeat a `tools/` test name.
- CO-16: passes. No JavaScript was added. The template change is a message and an error span.
- Standards §4 (no notes or response values in logs): passes. The diff adds no logging. The error message does not repeat the note.
- INV-1 and design F-6 (fail-closed section save): pass. A rejected note blocks the whole section, like a blank answer.
- P-2 and AGENTS.md "What you must never change": pass. No file under `harness/plans/`, no check and no locked test is in the diff. The edits under `docs/` are recorded as architect overrides in standards-gaps §7, following the CHK-0015 and CHK-0016 precedent.
- Standards-gaps §7 entry for the F-3 and F-5 fixes: passes. It names the new test file and the migration, as the CHK-0016 F-6 entry did for new files.
- Records read: `harness/reviewers/architecture.reviewer.md`, `AGENTS.md`, `docs/specs/standards.md` §1, §2 and §7, `docs/specs/standards-gaps.md` §6 and §7, `docs/specs/schema.md` M-2 and M-3, `docs/specs/checks/CHK-0017-phase4-step6-review.md`, `csflite/assessments/models.py`, `forms.py` and `views.py`, and the list of `docs/specs/checks/` to number this review.
- Note for the caller: none of the CHK records in `docs/specs/checks/` has a finding status other than `Open`, CHK-0017 included. The architect's decisions are recorded only in `standards.md` and `standards-gaps.md`. This is the current practice, and no rule requires otherwise.
