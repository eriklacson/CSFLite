---
reviewed: branch feat/phase4-web-interface, origin/master..HEAD (commits cd5944d, 1d47b8f, 07821bf, 43fb458, 144cff3, 0761075), plan phase4-web-interface Step 5, tasks T-39 to T-43
reviewer: architecture
verdict: findings
findings_count: 8
date: 2026-12-29
review_file: docs/specs/checks/CHK-0015-phase4-step5-review.md
---

# Review: Phase 4 Step 5, assessments

Verdict: findings, all of severity flag. The most important is F-1: INV-33 makes "many Results per assessment, old ones kept" a MUST, but G-3 still lists that question as an open conflict.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Fixed | INV-33 settles open gap G-3 (one Result or many) without recording it |
| F-2 | standard_violation | flag | Fixed | Eight locked tests were edited (commit 0761075). The architect's override of P-3 is not recorded in any repo file |
| F-3 | missing_required_element | flag | Fixed | Two new G-22 clauses in standards §6 have no MUST, SHOULD or MAY |
| F-4 | unstandardized_pattern | flag | Fixed | Records edited by T-39 still describe G-1 as open, and the gap counts were not updated |
| F-5 | unstandardized_pattern | flag | Fixed | ADR-0009's body and `AGENTS.md` still contradict ADR-0009 amendment 1 |
| F-6 | unstandardized_pattern | flag | Fixed | The records still say the model is not built, but the code now has it |
| F-7 | unstandardized_pattern | flag | Fixed | The Scope screen validates the name in the view with no Django form, and the label has no length limit |
| F-8 | unstandardized_pattern | flag | Accepted | The real list page at `/` keeps the placeholder line "CSFLite is running." only so an old check passes |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md` INV-33 (line 126). `docs/specs/standards-gaps.md` G-3 (line 30).
- Decision: INV-33 says "finishing again MUST write a new Result. Old Results MUST be kept." So an assessment has many Results.
- Rule checked: G-3 in `standards-gaps.md` is an open CONFLICT on exactly this point. Scope D-4 reads as one Result per assessment. Schema and ADR-0009 say many. Today the row says only "Follows schema", and its Owner is still the Architect. The architect's G-12 decision does answer G-3 in practice, but G-3 is not marked RESOLVED, and INV-33 does not cite it. INV-8 cites G-3 and G-12 together, with no resolution.
- Why it matters: The records now contain a MUST built on a conflict they still call open. Scope D-4 still reads the other way.
- Recommendation: The architect decides whether the G-12 decision also resolves G-3. If it does, mark G-3 RESOLVED, cite it in INV-33, and decide whether scope D-4 needs a note. If it does not, INV-33's "many Results" clause rests on an open gap.
- Resolution: Fixed in commit 0724780. Architect decision, 2026-12-29.

### F-2 — standard_violation — flag

- Status: Fixed
- Location: commit 0761075. It edits 8 locked tests (from the caller). The test files that use the database for the home page are `tests/web/test_https.py`, `test_login.py`, `test_logout.py`, `test_database.py` and `test_health.py`.
- Decision: Locked tests were changed after they were locked, because `/` now reads the database.
- Rule checked: P-3 in `harness/rules.md` says a task's tests do not change after their hash is taken (install status unbuilt). `AGENTS.md`, "What you must never change", says the same. The caller says the architect approved this edit on 2026-12-29. I found no record of that approval in the repo. The string 2026-12-29 appears nowhere under `harness/`. No ADR or plan amendment mentions it. The earlier override of a process rule was recorded as plan Amendment 1 and ADR-0014.
- Why it matters: An override that is not written down looks the same as a rule break to the next reviewer, and it sets a precedent no one can see.
- Recommendation: Record the override the same way Amendment 1 was recorded, or in the step's CHK record. Name the 8 tests and say why they were changed. I could not read the commit itself (see "What was checked"), so confirm that the edits only add database access and do not weaken any assertion.
- Resolution: Recorded in `standards-gaps.md` section 7 (commit 0724780). Architect decision, 2026-12-29.

### F-3 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/standards.md` §6, "Upload size" row (line 205).
- Decision: "At most 10 evidence files per response" and "Django's upload memory settings keep their defaults (2.5 MB)" are written with no strength word. The other G-22 clauses in §6 use MUST.
- Rule checked: The Strength legend in the `standards.md` header (line 18) says rules use **MUST**, **SHOULD** or **MAY**. It has no rule ID. No other rule covers this.
- Why it matters: Without a strength word, a later reviewer cannot tell whether going over 10 files fails review.
- Recommendation: The architect gives both clauses a strength before T-65 and T-72 build them.
- Resolution: Fixed in commit 0724780. Architect decision, 2026-12-29.

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md` line 32 (the "Out of scope: tenancy" paragraph) and header lines 5 to 7. `docs/specs/standards-gaps.md` §6 Coverage (lines 124 to 133) and header lines 5 to 6.
- Decision: T-39 resolved G-1, G-12 and G-22. Three things were not updated:
  - `standards.md` line 32 still says "ADR-0009 and `schema.md` put some of these in the Phase 4 tables. That conflict is G-1."
  - Neither file's version or date changed. `schema.md` moved to 0.2.
  - The gaps coverage table has no line for the 3 gaps resolved on 2026-12-29. It does have lines for earlier resolutions, such as "Gaps resolved by the architect 2026-12-28".
- Rule checked: No rule ID covers keeping records consistent. The reviewer instructions require reporting a record that says something no longer true. T-39's acceptance ("each named item is recorded and marked RESOLVED") is met for the rows themselves.
- Why it matters: The paragraph that scopes the whole standards file still says a conflict exists that the same file now calls resolved.
- Recommendation: Update line 32, the coverage table and the headers. Both files are in T-39's file list, so this would be a fix under T-39 or a later listed task, as the architect decides.
- Resolution: Fixed in commit 0724780. Architect decision, 2026-12-29.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/adr/ADR-0009-tenant-ready-data-model.md` lines 24 to 38, 43 to 44, 57 to 58 and 64. `docs/specs/adr/README.md` line 18. `AGENTS.md`, "Doc templates" section. `docs/specs/schema.md` lines 5, 15 and 255.
- Decision: Amendment 1 says "The rest of this ADR stands for the multi-tenant release." The body is unchanged and still says several things that are no longer true:
  - "The MVP seeds exactly one Organization row."
  - The release "does not alter the five MVP tables". There are now four, and the release does alter them.
  - "Moving to multi-tenant adds tables. It does not rewrite the MVP tables."
  - "Every MVP table carries a column the MVP does not use."

  The ADR index title is still "Single-tenant MVP on a tenant-ready data model". `AGENTS.md` still says "ADR-0009 and `schema.md` still describe tenant-ready tables; see G-1". The `schema.md` row-level security line still says "No schema change needed".
- Rule checked: No rule ID. The amendment is backed by the architect's G-1 decision, so the new claims are supported. The old claims left in place contradict it.
- Why it matters: A reader who skips the amendment gets the opposite of the decision. `AGENTS.md` sends every agent to a gap that is now closed.
- Recommendation: The architect decides whether to mark the stale ADR lines as superseded by amendment 1, retitle the index entry, and update `AGENTS.md`. `AGENTS.md` and the ADR README are not in T-39's file list, so this needs the architect's say-so or a listed task.
- Resolution: Fixed in commit 0724780. Architect decision, 2026-12-29.

### F-6 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/schema.md` line 13 ("Nothing here is implemented yet"). `docs/specs/standards.md` INV-21, INV-33 and INV-34, all marked Install status `unbuilt` with "*mechanism proposed*".
- Decision: `csflite/assessments/models.py` and migration `0001_initial.py` now build M-2. `tests/web/test_assessment_model.py` now has the proposed mechanisms: a UUID key test, a UTC test (INV-21), `test_no_tenancy_fields` (INV-34) and `test_a_new_assessment_is_a_draft` (part of INV-33).
- Rule checked: The reviewer instructions say a disagreement between a record and the code is reported, not resolved. No rule says when install status changes. Earlier steps also left INV-17 at `unbuilt` after its tests existed, so this may be a deliberate practice.
- Why it matters: The coverage counts in standards §7 understate what is installed.
- Recommendation: The architect decides whether install status is updated per step or only at the end of Phase 4, and whether the `schema.md` mode banner changes now.
- Resolution: Fixed in commit 0724780. Architect decision, 2026-12-29.

### F-7 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/views.py` `assessment_new` (lines 126 to 135). `csflite/assessments/models.py` line 21 (`label = models.TextField()`).
- Decision: The view reads `request.POST["organization"]`, strips it, and checks that it is not empty. It does not use a Django form. The label has no maximum length.
- Rule checked: CO-5 in `standards.md` says intake validation MUST live in the Django form and the import view. Its evidence (design §14, arch TB-8) is about responses and imports, so it may not cover the Scope screen. CO-2 says the app holds "forms" but sets no rule on when to use one. G-22 and §6 set no limit on label length. No rule clearly covers this.
- Why it matters: This is the first POST that writes a model, so it becomes the pattern for step 6. The organization name is confidential data with no size limit.
- Recommendation: The architect decides whether CO-5 covers the Scope screen (if it does, this is a MUST and would be a block), and whether the label needs a length limit.
- Resolution: Fixed in commit 0724780. Architect decision, 2026-12-29.

### F-8 — unstandardized_pattern — flag

- Status: Accepted
- Location: `csflite/assessments/templates/assessments/list.html` line 8. `harness/plans/phase4-web-interface/phase4-web-interface.check.sh` line 444 (T-13 check: "/ does not show the placeholder").
- Decision: The real assessment list keeps the step 2 placeholder text "CSFLite is running.", so the approved T-13 check and the locked tests that look for it still pass.
- Rule checked: No rule covers keeping placeholder content in a delivered page to satisfy a check that has been superseded. P-2 stops the plan's check from changing, which is why the text stays. Design §13 says `/` is the "Assessment list" and says nothing about this text.
- Why it matters: The checks now depend on placeholder text in a delivered page. Removing the text later breaks T-13 and any test that looks for it.
- Recommendation: The architect decides whether the line stays for good, or whether a plan amendment retires the T-13 text check.
- Resolution: Recorded in `standards-gaps.md` section 7 (commit 0724780). Architect decision, 2026-12-29.

## What was checked

- Limitation. I had no shell, so I could not run `git diff origin/master..HEAD` or read the commits. Git objects in `.git/` are compressed and cannot be read with the tools I had. I reviewed the current files the step touches: the plan's Step 5 rows, the check script cases for T-39 to T-43, `models.py`, `0001_initial.py`, `views.py`, `urls.py`, `mock.py`, `list.html`, `scope.html`, `settings.py`, `Dockerfile`, `tests/web/test_assessment_model.py`, `tests/web/test_assessment_pages.py`, `tests/container/smoke.py` (steps 4 and 5), `standards.md`, `standards-gaps.md`, `schema.md` and ADR-0009. I could not see what commit 0761075 changed in the 8 locked tests (F-2). I could not confirm that no `docs/` file outside T-39's list changed. That is the T-39 check's job, and it passed per the caller.
- The standards record has no section titled "Review checklist", so no checklist was run.
- INV-21 (UUID keys, UTC times): passes. The model uses a `UUIDField` primary key, with `USE_TZ = True` and `TIME_ZONE = "UTC"`. Tests exist.
- INV-33 (lifecycle): passes for what Step 5 builds. A new assessment starts as `draft` with `completed_at` empty. The rest is for steps 6 and 7.
- INV-34 (no tenancy fields): passes. There is no `organization_id` and no Organization model. Tested.
- Schema M-2: passes. The fields match exactly (`id`, `label`, `status`, `created_at`, `completed_at`). The status choices match.
- CO-14 (every schema change is a migration): passes. `0001_initial.py` matches the model. The T-41 check runs `makemigrations --check`. The CI mechanism is still only proposed.
- CO-7 (reference data only in the lookup): passes. The model holds no weights or questions. The sections come from `get_lookup()`.
- CO-2 (layout): passes. The model, views and templates are in `csflite/assessments/`.
- CO-10 (web tests live in `tests/web/`): passes.
- INV-17 (login on every page in public mode): passes. Tests and smoke step 5 cover `/`, `/assessments/new`, the section and results pages, and a POST with no session.
- INV-19 (CSRF on every POST): passes. The middleware is on, the Scope form has `{% csrf_token %}`, and the 403 test exists.
- Standards §4 (no organization names in logs): passes. A canary label is checked in captured logs in pytest and in the container logs in smoke step 5. The Gunicorn access log records paths, which carry only UUIDs.
- INV-25 (no migrate on boot): passes. `migrate` runs only as a command in compose and smoke.
- INV-26 (container): passes. One worker, bind `0.0.0.0:${PORT}`, `HEALTHCHECK` unchanged.
- Standards §6 (G-22): passes. The Gunicorn `--timeout 120` matches the row, and the list at `/` is newest first with no pagination (`Meta.ordering`, tested).
- Design §13 routes: pass. `/`, `/assessments/new`, `/assessments/<id>/section/<n>` and `/assessments/<id>/results` match the table. An unknown ID gets a 404.
- T-42 (`MOCK_SCOPE` removed): passes. It is gone from `mock.py` and the views. `MOCK_FORMS`, `MOCK_RESULTS` and `MOCK_EXPORTS` remain.
- G-1 and G-22 are recorded RESOLVED in `standards-gaps.md`, and G-12 is recorded RESOLVED through INV-33. The paired edits to `schema.md` 0.2 and ADR-0009 amendment 1 were checked for consistency (F-4, F-5).
- G-2 (evidence path) stays open. Amendment 1 correctly leaves it open.
- Process rules P-2 and P-3 in `harness/rules.md` were checked. ADR-0014 and plan Amendment 1 were checked as the precedent for recording an override.
- `AGENTS.md` (records, the "What you must never change" list) was checked. Records read: `harness/reviewers/architecture.reviewer.md`, and the list of `docs/specs/checks/` to number this review.
