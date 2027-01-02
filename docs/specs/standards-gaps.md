---
doc: standards-gaps
mode: build
system: CSFLite
version: 0.2
date: 2027-01-02
source: docs/specs/architecture.md v0.1, docs/specs/schema.md v0.2
stack_ref: docs/specs/architecture.md §3
---

# Standards gaps — CSFLite

> **Purpose.** Records where the sources are silent, disagree, or leave an item open. `standards.md` writes no rule for these. Each gap names the standards rows it affects.
> **Status vocabulary.** `CONFIRMED` · `PARTIAL` · `ABSENT` · `UNSPECIFIED` · `UNVERIFIED`
> **Type vocabulary.** `CONFLICT` = two sources disagree. `UNRECORDED` = decided, but not in an ADR. `SILENT` = no source covers it. `UNVERIFIED` = cannot be checked from the repository. `OPEN` = a source already lists it as an open item.
> **Owner.** A placeholder for you to assign, as in `architecture.md` §8.

Same scope as `standards.md`: Phase 4, tenancy excluded. Section numbers in "Affects" refer to `standards.md`.

**Short names.** *arch* = `docs/specs/architecture.md`. *schema* = `docs/specs/schema.md`. *design* = `docs/specs/phase-4/phase-4-web-interface.md`. *brief* = `docs/specs/csflite-spec-brief.md`. *scope* = `docs/specs/phase-4/web-interface-scope.md`.

---

## 1. Conflicts between sources

| ID | Type | Gap | Sources | What `standards.md` does now | Owner | Affects |
|---|---|---|---|---|---|---|
| G-1 | CONFLICT | Tenancy timing. The architect directed that tenancy is a later phase. Design §3 and scope agree: organizations and tenancy are out of Phase 4. ADR-0009 and schema still put `organization_id`, composite foreign keys, a seeded Organization row and `current_organization(request)` into the Phase 4 tables. ADR-0009, `AGENTS.md` and arch TB-2 agree there are no tenants in Phase 4. The disagreement is only about the tenant-ready columns and the Organization row | ADR-0009. schema §1 to §4, §6. scope §5 NG-2. design §3 | RESOLVED 2026-12-29. Architect: no tenancy columns in Phase 4. `schema.md` 0.2 and ADR-0009 amendment 1 drop `organization_id`, the composite foreign keys, the Organization row and `current_organization(request)` for Phase 4. The tenancy phase adds them back. INV-34 | Architect | Scope, §2 Data model, INV-12 |
| G-2 | CONFLICT | Evidence storage path. Design: `<assessment id>/<random name>.<ext>`. Schema: `org/<organization_id>/<random>`, with no extension shown. The `org/` prefix is a tenancy feature (G-1) | design §8. schema M-4. ADR-0009 | RESOLVED 2026-12-31. The architect decided: follow the design, `<assessment id>/<random name>.<ext>`. There is no `org/` prefix (INV-12, INV-34) | Architect | INV-12 |
| G-3 | CONFLICT | Results per assessment. Scope says "an immutable result snapshot per assessment", which reads as one. Schema and ADR-0009 say an assessment can have many, and the latest is current. Design §8 says only "Immutable snapshot", with no count | scope §4 D-4. schema M-5. ADR-0009. design §8 | RESOLVED 2026-12-29. Architect, with G-12: an assessment can have many Results, and old ones are kept. Follows schema M-5. INV-33. Scope §4 D-4 is not amended | Architect | INV-8 |
| G-4 | CONFLICT | Base image tag. The design said `python:3.12-slim`. AD-11 and arch §3 say `python:3.12.15-slim`, pinned to a patch | design §12. arch §3, AD-11 | RESOLVED 2026-12-05. The design now says `python:3.12.15-slim` | Architect | CO-12 |
| G-5 | CONFLICT | The brief contradicts itself on path configuration. Its §3 Path Configuration contract says it is retired in Phase 4 and replaced by the design §9 environment variables. Its §3 Design Rules and §5 Boundary Rules still say paths resolve only through `path_config.json`, and §12 says those are rewritten only once Phase 4 ships. It is unclear which applies to web code built before then | brief §3, §5, §12. design §9, §15 | RESOLVED 2027-01-02. The brief was rewritten for the web app (plan T-85). Paths and settings come from environment variables (design §9). `path_config.json` is deleted | Architect | CO-8 |
| G-23 | CONFLICT | Changing a subcategory. Brief §8 (binding) says a change needs `csf_lookup.csv` "and the corresponding governance template row". ADR-0004 and design §8 say the template is regenerated once and then frozen | brief §8. ADR-0004. design §8 | CO-15 follows ADR-0004 | Architect | CO-15 |
| G-24 | CONFLICT | AD-11 relies on `poetry.lock` for exact versions. `.gitignore` lists `poetry.lock`. The file is tracked, so the pin holds today. If it is deleted and regenerated, git ignores the new file | arch AD-11. `.gitignore` | CO-12 notes it | Architect | CO-12 |

---

## 2. Decisions without an ADR, and precedence

| ID | Type | Gap | Sources | What `standards.md` does now | Owner | Affects |
|---|---|---|---|---|---|---|
| G-6 | UNVERIFIED | Document precedence. Brief §5 and §10 say `docs/assessment_philosophy.md` wins methodology conflicts. Arch and design call the brief contract-binding. These can both hold, but `assessment_philosophy.md` was not reviewed, so no rule here has been checked against it | brief §5, §10. arch header. design header | Precedence note names it | Architect | Precedence note |
| G-7 | UNRECORDED | AD-11 (pin every dependency) and AD-12 (public-mode login in middleware) are marked "Not yet in an ADR" | arch §7 | Cites arch alone for both | Architect | CO-12, INV-17 |

---

## 3. Silent sources

### Code organization

| ID | Type | Gap | Sources | What `standards.md` does now | Owner | Affects |
|---|---|---|---|---|---|---|
| G-8 | SILENT | Django project and app layout. Where settings, models, views, forms and templates live. Where web tests go once brief §5 is retired. Python naming rules beyond Black and Ruff | brief §5, §12 | Partly resolved 2026-12-05 (ADR-0013). CO-2 sets the layout. CO-10 sets where web tests go. Python naming rules beyond Black and Ruff are still open | Architect | CO-2, CO-10 |
| G-9 | SILENT | "`assess_helpers.py` unchanged, verified by diff" names no baseline commit or tag | design §17. scope | RESOLVED 2026-12-05. CO-4 names `20299b4`, the last commit that changed the file before Phase 4 | Architect | CO-4 |

### Invariants

| ID | Type | Gap | Sources | What `standards.md` does now | Owner | Affects |
|---|---|---|---|---|---|---|
| G-10 | SILENT | `/healthz`. The container health check targets `/healthz`. The login is checked in middleware. No source says `/healthz` skips the login, or what it checks. Also, a network run sets `CSFLITE_ALLOWED_HOSTS` to the operator's domain only. A health check that probes `localhost` would then get Django's 400. ADR-0011 settles one part: `/healthz` is exempt from the HTTPS redirect (INV-30) | design §10, §12, §13. AD-12 | RESOLVED 2026-12-23. `/healthz` skips the login: INV-17 is amended. The health check sends a `Host` taken from `CSFLITE_ALLOWED_HOSTS`, so INV-15 is unchanged. `/healthz` returns `ok` and does not touch the database, so a slow database cannot make the container restart: INV-26 | Architect | INV-15, INV-17, INV-26, INV-30 |
| G-11 | SILENT | Transactions. A rejected import must leave no row. Removing evidence deletes a file and a row. No source says where transactions are used, or what happens when the file delete fails | design §8, §14, §17 | RESOLVED 2026-12-31. The architect decided: an import runs in one transaction. Removing evidence deletes the row first, then the file. A failed file delete leaves an unused file on disk and is logged (INV-2, INV-13) | Architect | INV-2, INV-13 |
| G-12 | SILENT | Assessment lifecycle. `status` is `draft`, `in_progress` or `completed`. No rule says when it changes, whether a completed assessment can be edited, or when a new Result is generated | schema M-2, M-5 | RESOLVED 2026-12-29. Architect: INV-33. `draft` on create, `in_progress` on the first saved answer, `completed` plus a Result when the last section is finished with all 25 answered. Import saves as `completed`. A completed assessment can be edited; an edit sets `in_progress`, and finishing again writes a new Result. Old Results are kept | Architect | INV-8 |
| G-13 | SILENT | CSRF. Design picks Django partly for CSRF. No source requires CSRF protection | design §7 | RESOLVED 2026-10-24. Architect approved INV-19 | Architect | INV-19 |
| G-14 | SILENT | Debug mode on a public deployment. `CSFLITE_DEBUG` defaults off. No guard stops it being on with `CSFLITE_PUBLIC=true` | design §9, §10 | RESOLVED 2026-10-24. Architect approved INV-20 | Architect | INV-20, §4 |
| G-15 | SILENT | Secrets in git history. Ruff `S105` to `S107` check source only. Bandit runs at HIGH, which skips its hardcoded-password checks (they are LOW). No history scan exists. Adding one means a tool outside the stated stack | arch §6. `pyproject.toml`. CI workflow | Rule approved 2026-10-24 (INV-18 history clause). Scanner approved 2026-11-08: `gitleaks`, run in CI (jig `lean-security` LS-13). RESOLVED 2026-12-24. gitleaks 8.30.1 scans the full git history in CI (`.github/workflows/security.yaml`), and `architecture.md` §3 lists it. TD-3 closed | Architect | INV-18 |
| G-16 | UNVERIFIED | Required merge check. CI runs on every pull request. Whether a branch rule makes it required is a GitHub setting, not visible in the repo | CI workflow | INV-24 is UNVERIFIED | Architect | INV-24 |
| G-25 | SILENT | TLS for network runs. The password and session cookie cross the network, and no source said who terminates TLS or requires HTTPS | design §10, §11 | RESOLVED 2026-11-22. ADR-0011 and INV-30: the operator terminates TLS, and the app requires HTTPS in public mode | Architect | OI-4, INV-17, INV-30 |

### Failure semantics

| ID | Type | Gap | Sources | What `standards.md` does now | Owner | Affects |
|---|---|---|---|---|---|---|
| G-17 | SILENT | No behavior is stated for an unreachable database, failing or slow object storage (Phase 7, ADR-0011), or an unhandled exception. No error page rule | — | RESOLVED 2027-01-02. The architect decided: one plain page, status 500, for an unhandled exception and an unreachable database. No stack trace and no other detail. F-2 and F-4 are now specified. F-3 stays n/a until Phase 7 (ADR-0011) | Architect | F-2, F-3, F-4 |
| G-18 | SILENT | Bad reference data at boot. `csf_lookup.csv` is checked by the test suite only. No source says what the app does if the file is missing or invalid at boot | arch TB-7. design §8 | RESOLVED 2026-12-28. The architect decided: the app refuses to start. The error names the path it tried and the setting `CSFLITE_CSF_LOOKUP`, so the operator can point it to another file. F-9 is now specified | Architect | F-9, INV-10 |
| G-19 | SILENT | Results with missing rows. The scoring guard catches blank responses, not missing rows. No source says what the results view does with fewer than 25 rows | design §14. schema M-3 | RESOLVED 2026-12-30. The architect decided: Next on the last section saves it, writes no Result and opens the Results screen. With no Result, the screen says the assessment is not finished and links to the first section with a blank (INV-33). The scoring call refuses fewer than 25 answers. A blank is never counted as No. F-11 is now specified | Architect | INV-7, F-11 |

### Logging, environments, limits

| ID | Type | Gap | Sources | What `standards.md` does now | Owner | Affects |
|---|---|---|---|---|---|---|
| G-20 | SILENT | Log content and retention. Nothing on secrets or organization data in logs, or how long logs are kept | arch §6 | Log content: RESOLVED 2026-10-24, architect approved both §4 rules. Retention still UNSPECIFIED | Architect | §4 |
| G-21 | SILENT | Environments. An operator-deployed network run can be publicly reachable, but its data class is not stated. arch OI-9 implies real data. A network run's deploy trigger is the operator's own. No preview or staging environment is defined | design §11. arch OI-9 | §5 rows UNSPECIFIED | Architect | §5 |
| G-22 | SILENT | Limits. No rule for files per response, import CSV size, Django upload memory settings, request timeout, or pagination of `/` | design §8, §13 | RESOLVED 2026-12-29. Architect, §6: 10 evidence files per response, import CSV at most 1 MB, Django upload memory defaults, Gunicorn timeout 120 seconds, no pagination on `/`, newest first | Architect | §6 |
| G-26 | SILENT | Fixed paths or settings. CHK-0007 #4 asked whether `CSFLITE_CSF_LOOKUP` and `CSFLITE_MEDIA_ROOT` should become fixed paths, as the database path did (CHK-0010 F-11). No source recorded an answer | CHK-0007 #4. design §9 | RESOLVED 2026-12-28. The architect decided: both stay settings the operator can change. The design §9 paths stay the defaults | Architect | CO-7, CO-20, F-9 |

---

## 4. Open items already in the sources

These are recorded in the sources already. They are listed here only for the standards rows they hold open. Tenancy-only items (OI-S1, OI-S2, OI-S4 to OI-S9) are left out.

| Source ID | Item | Affects |
|---|---|---|
| arch OI-3 | How the operator password is stored and compared. Resolved 2026-12-28: INV-31 | none now |
| arch OI-4 | Session cookie flags and lifetime. Resolved 2026-12-28: INV-32 | none now |
| arch OI-5 | Rate limiting on `/login`. Resolved 2026-12-28: §6 | none now |
| arch OI-6 | RESOLVED 2026-12-31. Upload checks beyond the extension: none. The file contents are not checked (INV-3) | INV-3 |
| arch OI-7 | Evidence not encrypted or scanned by the app. Accepted in design §18 | none |
| arch OI-8 | No audit trail. Schema says M-10 AuditLog closes it, but M-10 is tenancy work and out of scope, so it is open again for Phase 4 | No row |
| arch OI-9 | No backup or restore procedure | §5 production row |
| arch OI-10 | Encryption in transit to PostgreSQL and Spaces not stated. Phase 7 (ADR-0011). Browser-to-app transit is decided by INV-30 | No row. Needs a rule once decided |
| arch OI-11 | `django-storages` not confirmed on Django 5.2. Phase 7 (ADR-0011) | CO-12, INV-11 |
| arch OI-12 | No library chosen to read `DATABASE_URL`. Phase 7 (ADR-0011) | CO-12 |
| arch OI-14 | Django 5.2 and Python 3.12 support end dates | CO-12 |
| arch OI-15 | pandas held at 2.3.1 | CO-4, INV-9 |
| schema OI-S3 | Weights and recommendations shared, not per organization | none in Phase 4 |

---

## 5. Sources not reviewed

| Source | Why it matters |
|---|---|
| `docs/assessment_philosophy.md` | Claims precedence over all docs (G-6) |
| `docs/specs/checks/CHK-0001` to `CHK-0004` | Cited by ADR-0003, ADR-0007 and design §16. Their findings were taken as summarized there |
| `docs/specs/phase-4/ux/` | Prototype and wireframes. No engineering rules |

---

## 6. Coverage

| Measure | Count |
|---|---|
| Conflicts | 7 (G-1 to G-5, G-23, G-24) |
| Decisions without an ADR | 1 (G-7) |
| Silent | 16 (G-8 to G-15, G-17 to G-22, G-25, G-26) |
| Unverified | 2 (G-6, G-16) |
| Source open items referenced | 13. 3 of them (arch OI-3 to OI-5) resolved 2026-12-28, 1 (arch OI-6) resolved 2026-12-31 |
| Proposed rules in `standards.md` that rest on a gap | 0. All 5 rules and 2 clauses were approved 2026-10-24 (CO-8, INV-19, INV-20, two in §4, clauses in INV-17 and INV-18) |
| Gaps resolved by that approval | 2 (G-13, G-14). G-20 in part |
| Gaps resolved by ADR-0011 | 1 (G-25) |
| Gaps resolved by aligning the design | 1 (G-4) |
| Gaps resolved by the architect 2026-12-28 | 2 (G-18, G-26) |
| Gaps resolved by the architect 2026-12-29 | 4 (G-1, G-3, G-12, G-22) |
| Gaps resolved by the architect 2026-12-30 | 1 (G-19) |
| Gaps resolved by the architect 2026-12-31 | 2 (G-2, G-11) |
| Gaps resolved by the architect 2027-01-02 | 1 (G-17) |
| Gaps resolved by the spec brief rewrite 2027-01-02 | 1 (G-5) |

---

## 7. Recorded overrides

| Date | Override | Why | Decided by |
|---|---|---|---|
| 2026-12-29 | One-time edit of 8 locked tests, against P-3 (CHK-0015 F-2). Six gained `@pytest.mark.django_db`: `test_health.py::test_home_page_answers`, `test_health.py::test_loopback_hosts_are_answered` (2 cases), `test_https.py::test_local_mode_does_not_redirect_or_send_hsts` (2 cases), `test_login.py::test_local_mode_needs_no_login`. Two startup tests request `/assessments/new` in place of `/`: `test_config.py::test_logs_go_to_stdout_and_never_hold_the_secret_key`, `test_database.py::test_starting_the_app_runs_no_migrations`. No assertion changed | Step 5 made `/` the real assessment list, which reads the database. The tests assumed `/` never did | Architect |
| 2026-12-29 | The assessment list at `/` keeps the line "CSFLite is running." for good (CHK-0015 F-8) | Locked tests and the T-13 check look for it. It is a harmless status line | Architect |
| 2026-12-29 | Review fixes are recorded here. CHK-0015 F-7: `csflite/assessments/forms.py` (`ScopeForm`) and `tests/web/test_scope_form.py` were added after T-39 to T-43 were done. No plan task or check names them. The tests were written first and failed before the form existed. The full test suite runs them (CHK-0016 F-6) | Fixes from a step review come after the step's tasks are done, so no task check covers them | Architect |
| 2026-12-29 | Step 6 records updated outside the plan's file list (CHK-0017 F-1). `standards.md` install status for every row touched by step 6, INV-4's mechanism, INV-33's amendment, the new INV-36, and the `schema.md` M-3 banner and notes limit. No step 6 task may edit `docs/` | Standards §7 says install status is updated at the end of each step. The plan's file list gives step 6 no docs task, so both rules could not be met | Architect |
| 2026-12-29 | One locked assertion removed from `tests/container/smoke.py` `step_4()` (CHK-0017 F-2): `check(not re.search(r"(?i)method=.?post", body), f"section {n} has no POST form")`. The step 4 smoke now expects the Prototype content banner only on the Results screen. The T-36 check in `phase4-web-interface.check.sh`, which refuses a POST form on the section screens, no longer holds against the current code. The check is not changed | Step 6 makes the section screens real forms that post, so a step 4 assertion that they do not post cannot hold | Architect |
| 2026-12-29 | Step 6 review fixes (CHK-0017 F-3, F-5): `tests/web/test_answer_review_fixes.py` and migration `0003_notes_limit.py` were added after T-44 to T-47 were done. No plan task or check names them. The tests were written first and failed before the code. The full test suite runs them | Same as the CHK-0016 F-6 entry above | Architect |
| 2026-12-29 | CHK-0018 fixes, all records except one test: INV-36 (the import checks notes in its own view), INV-4 (the `update()` and `bulk_create()` ban gets a mechanism), INV-33 (no new Result for an unchanged walk-through), `schema.md` M-2 `completed_at` note. `tests/web/test_response_writes.py` was added after the step's tasks were done. It was shown to fail on a planted `responses.update()` call before it was kept | Same as the CHK-0016 F-6 entry above | Architect |
| 2026-12-30 | Step 7 records updated outside the step's tasks (CHK-0019 F-3). `standards.md` install status for every row touched by step 7, and the `schema.md` M-5 banner. This override covers step 7 only | Standards §7 says install status is updated at the end of each step. No step 7 task covers those edits | Architect |
| 2026-12-30 | Four assertions removed or replaced in `tests/container/smoke.py` `step_4()` (CHK-0019 F-2): the dash placeholders on Results, the two disabled export buttons, and the Prototype content banner in local mode and in public mode. A check that Results says the assessment is not finished replaces the first. The T-37 check, which expects the placeholders, no longer holds against the current code. No check is changed | Step 7 makes the Results screen real, so the old assertions cannot hold | Architect |
| 2026-12-30 | CHK-0019 fixes, records only: CO-3 and CO-6 allow the shared scoring module, CO-3 says totals are reporting, CO-13 fixes the export column order, F-11 covers all answered with no Result, and the `standards.md` header and dates say step 7 | Fixes from a step review come after the step's tasks are done | Architect |
| 2026-12-30 | One-time edit of a locked test, against P-3 (CHK-0020 F-1). In `tests/web/test_results_page.py`, the assertion that both export buttons are disabled is removed, and `test_start_over_and_the_disabled_exports` is renamed to `test_start_over_and_no_placeholders`. The other assertions are unchanged. `test_exports.py::test_results_links_to_both_exports` checks the new links | Step 8 turns the exports on, so the old assertion cannot hold | Architect |
| 2026-12-30 | Step 8 records updated outside the step's tasks (CHK-0020 F-2, F-4). `standards.md` install status for every row touched by step 8, the header, and the F-11 rule that an export with no Result returns 404. This override covers step 8 only | Standards §7 says install status is updated at the end of each step. No step 8 task covers those edits | Architect |
| 2026-12-31 | Step 9 records and fixes made outside the step's tasks (CHK-0021 F-1 to F-5). `standards.md` install status and mechanisms for every row touched by step 9, the INV-37 amendment, F-8, and `schema.md` M-4 and banner. `EvidenceForm` and `tests/web/test_evidence_review_fixes.py` were added after T-62 to T-70 were done. No plan task or check names them. The tests were written first and failed before the form existed. This override covers step 9 only | Standards §7 says install status is updated at the end of each step. No step 9 task covers those edits, and fixes from a review come after the tasks are done | Architect |
| 2026-12-31 | Step 10 records updated outside the step's tasks (CHK-0022 F-1, F-2). `standards.md` install status and mechanisms for every row touched by step 10, the `schema.md` label row, and the import file rules in design §14. This override covers step 10 only | Standards §7 says install status is updated at the end of each step. No step 10 task covers those edits | Architect |
| 2027-01-02 | CHK-0023 fixes, records only (F-1 to F-4): the partly installed count and INV-17, the accepted log risk in `standards.md` §4, the error detail row, and the CI row in `architecture.md` §3. The plan's file list gives step 11 no `architecture.md` edit. This override covers step 11 only | Fixes from a step review come after the step's tasks are done | Architect |
