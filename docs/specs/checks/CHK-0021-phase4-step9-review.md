---
reviewed: branch feat/phase4-web-interface, git diff origin/master...HEAD (Step 9 evidence files, tasks T-62 to T-70)
reviewer: architecture
verdict: findings
findings_count: 5
date: 2026-12-31
review_file: docs/specs/checks/CHK-0021-phase4-step9-review.md
---

# Review: Phase 4 Step 9, evidence files

The verdict is findings: no invariant is broken in the code I read, and the two block findings (F-1, F-2) are about where the upload checks live and a missing test for a MUST rule.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | standard_violation | block | Fixed | Upload checks are a plain function, but CO-5 says intake validation lives in the Django form |
| F-2 | missing_required_element | block | Fixed | The new Evidence model has no "no tenancy fields" test, which INV-34 uses for every other model |
| F-3 | standard_violation | flag | Fixed | `standards.md` still says the Step 9 controls are unbuilt |
| F-4 | standard_violation | flag | Fixed | INV-12 and INV-13 are now CONFIRMED but still have only a proposed mechanism |
| F-5 | unstandardized_pattern | flag | Fixed | Next and Remove also save chosen files, and a refused file stops Next, with no rule for either |

## Findings

### F-1 — standard_violation — block

- Status: Fixed
- Location: `csflite/assessments/forms.py`, `evidence_error()`. Called from `csflite/assessments/views.py`, `_attach_chosen()`.
- Decision: The type, size, empty file and file count checks are a plain function in `forms.py`. The view reads `request.FILES` itself and calls the function. No Django form handles the upload.
- Rule checked: CO-5 in `docs/specs/standards.md`: "Intake validation MUST live in the Django form and the import view." Its mechanism names `ScopeForm` and `SectionForm`. The §6 upload size row and F-8 also say "Form validation".
- Why it matters: This is a second way to validate input. Step 10 adds another upload, and may copy it. This finding rests on a strict reading: the function does sit in the forms module and outside the scoring layer.
- Recommendation: Decide whether to move the checks into a Django form, or to amend CO-5 so a validation function in `forms.py` counts.
- Resolution: Fixed in commit e8af555. Architect decision, 2026-12-31.

### F-2 — missing_required_element — block

- Status: Fixed
- Location: `csflite/assessments/models.py`, `Evidence`. `tests/web/test_evidence_storage.py`.
- Decision: The model is added without a test that it carries no `organization_id`.
- Rule checked: INV-34 in `docs/specs/standards.md` (MUST NOT). Its scope includes Evidence. Its mechanism is a `test_no_tenancy_fields` test for Assessment, Response and Result, and it says later models are unbuilt. I found no such test for Evidence.
- Why it matters: The model itself follows the rule today. Nothing would catch a later change that breaks it. The gap is small.
- Recommendation: Add the test in a new test file or by a recorded override, because the Step 9 tests are locked. Then name it in INV-34.
- Resolution: Fixed in commit e8af555. Architect decision, 2026-12-31.

### F-3 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md`: header, the INV rows below, and §7.
- Decision: Step 9 is complete, but the install status was not updated.
  - INV-3, INV-6, INV-11, INV-12, INV-13 and INV-37 say `unbuilt`.
  - INV-21, INV-22 and INV-34 still treat Evidence as unbuilt.
  - INV-17, INV-19 and CO-1 do not name the new evidence tests.
  - The header says the app is built up to step 8.
  - The §7 installed count is unchanged, and the file is still dated 2026-12-30.
- Rule checked: `standards.md` §7: "Install status is updated at the end of each step, for every row." No Step 9 task covers this. The overrides in `standards-gaps.md` §7 cover steps 6, 7 and 8 only.
- Why it matters: The record says controls that now exist do not. CHK-0019 and CHK-0020 raised the same problem.
- Recommendation: Allow the record update for Step 9 and record the override. A standing rule would stop this coming back.
- Resolution: Fixed in commit e8af555. Architect decision, 2026-12-31.

### F-4 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md`, INV-12 and INV-13.
- Decision: T-62 changes both rows from `PARTIAL` to `CONFIRMED`. The mechanism cells still say "mechanism proposed".
- Rule checked: The status note at the top of `standards.md`. `CONFIRMED` means the sources state the rule and how it is checked. `PARTIAL` means how it is checked is not stated. A check that no source names is marked "mechanism proposed".
- Why it matters: The two cells contradict each other. The tests now exist, in `test_evidence_storage.py` and `test_evidence_remove.py`, but the rows do not name them.
- Recommendation: Name the tests in both rows, together with the F-3 update, or set the status back to `PARTIAL`.
- Resolution: Fixed in commit e8af555. Architect decision, 2026-12-31.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/views.py`, `section()`, `_attach_chosen()` and `evidence_delete()`.
- Decision: The step makes these choices.
  - Next saves every chosen file, even when a blank answer then blocks it.
  - Remove also saves every chosen file in that section.
  - One refused file stops Next, so no answers are saved. If the answers are all valid, only the file error shows. The "Fix the marked questions" banner does not.
  - Remove is a POST that renders the section screen at the delete URL. It does not redirect, so that typed values stay on screen.
  - An empty file is refused.
- Rule checked: INV-37 covers only the Attach button, and says attaching or removing must not save answers. The code follows that. F-8 says the failure is "fail-closed for the file" and the section keeps its answers. No rule covers the five choices above. The `section()` docstring cites INV-37 for saving files on any button, which INV-37 does not say.
- Why it matters: Each choice can become a precedent without anyone having decided it. An operator may also not see that Next saved no answers.
- Recommendation: Accept these and add them to INV-37 or F-8, or say what should happen instead.
- Resolution: Fixed in commit e8af555. Architect decision, 2026-12-31.

## What was checked

I read the diff, the changed code and the records. I ran no tests, lint, security scan or smoke step. `standards.md` has no section titled "Review checklist".

- INV-1: passes. A file added before an answer creates a Response with a blank answer. Nothing is defaulted. Scoring, progress and the unfinished screen skip blank answers.
- INV-3 and F-8: pass. Nine extensions, any letter case, 25 MB cap. A refused file keeps the typed answers.
- INV-4: passes. The new Response write uses `objects.create`, which calls `save()`.
- INV-6, INV-7, INV-9: pass. Scoring and exports do not read Evidence. A parity test covers exports with files attached.
- INV-11: passes. Download is through a view, as an attachment. It is limited to the assessment in the URL. There is no media URL route, and WhiteNoise serves only static files.
- INV-12 and G-2: pass. The key is `<assessment id>/<random name>.<ext>`.
- INV-13 and G-11: pass. The row is deleted first. The file is deleted after the commit. A failed delete is logged with the evidence ID and no filename.
- INV-17 and INV-19: pass. The new routes have no login exemption. There are tests for no session and for a missing CSRF token.
- INV-21 and INV-22: pass. UUID key, UTC time, cascade delete of rows and files.
- INV-33 and INV-37: pass. Attach and Remove change no answer, note or status.
- INV-34: the model follows it. See F-2 for the test.
- Standards §4 logging: passes. I found no log call that holds an original filename. Upload, remove and smoke tests use marker names.
- Standards §6: passes. 10 files per question. Django upload memory defaults are unchanged. The Gunicorn timeout is 120 seconds.
- CO-1 and G-26: pass. The default is `/data/evidence`, and Compose passes the setting. The operator can move it, and `.env.example` says to keep it under `/data`.
- CO-8 and CO-20: pass. `CSFLITE_MEDIA_ROOT` is prefixed and listed.
- CO-14: passes. Migration `0005_evidence.py` creates the model.
- CO-12, CO-16, CO-17, CO-18: pass. The diff adds no dependency, JavaScript, cloud call or background job.
- INV-25 and INV-26: the diff changes neither migrations at startup nor the container build.
- A failed file write during upload is not handled. This falls under F-4 of `standards.md`, which is UNSPECIFIED (G-17), so it is not a finding.
- CI runs smoke steps 2 and 3 only. No rule requires step 9 there.
- `docs/` changes: `architecture.md`, `standards.md` and `standards-gaps.md`, all listed for T-62. The G-2, G-11 and OI-6 entries match design §8 and the code. The new clauses are marked as approved by the architect. I cannot verify that approval from the repository.
- Plan file: the diff changes only the status column for T-62 to T-70.
- A note outside the findings: `docs/specs/schema.md` is now out of date. Its banner says M-4 is not built. M-4 says the storage path is still open under G-2, and calls the field `file_key` where the code has `file`. T-62 does not list `schema.md`, so the F-3 update is a natural place to fix it.
