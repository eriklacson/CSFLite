---
doc: standards
mode: build
system: CSFLite
version: 0.2
date: 2026-12-30
source: docs/specs/architecture.md v0.1, docs/specs/schema.md v0.2
stack_ref: docs/specs/architecture.md §3
---

# Standards — CSFLite

> **Mode.** `build` = rules to enforce. The Phase 4 web application is built up to step 8 (CSV exports). Install status is current at the end of step 8.
> **Status vocabulary.** `CONFIRMED` · `PARTIAL` · `ABSENT` · `UNSPECIFIED` · `UNVERIFIED`
> **Status in this file.** `CONFIRMED` = the sources state the rule and how it is checked. `PARTIAL` = the sources state the rule, but not how it is checked, or part of it is open. `UNSPECIFIED` = the sources say nothing. `UNVERIFIED` = stated, but it cannot be checked from the repository.
> **Install status.** `unbuilt` → `installed` → `proven` (fired on a real regression and held). Only `proven` validates the control.
> **Locus.** `[G]` generator governance · `[P]` pipeline gate · `[R]` assisted remediation. A rule with no locus does not survive regeneration.
> **Strength.** **MUST** = required. A violation fails review. **SHOULD** = expected. A deviation needs a written reason. **MAY** = allowed.
> **Derivation.** Every rule cites its source in Evidence. A rule no source contains is marked **Proposed (not derived)** with a one-line reason. Once the architect approves it, it is marked **Approved (not derived, architect 2026-10-24)** and keeps its reason. A check no source names is marked *mechanism proposed*.
> **Imperative voice.** Invariants are written as rules, not observations.

This file is authoritative for the rules of this system. Rules are stack-dependent, so they are written against the stack recorded in `architecture.md` §3. A rule carried over from another system is re-stated here against this stack or it does not apply.

**Scope.** The Phase 4 web application: Assessment, Response, Evidence and Result, the local profile, and operator-deployed network runs in public mode. Hosted profiles are Phase 7 (ADR-0011).

**Out of scope: tenancy.** Tenancy belongs to a later phase (architect direction, 2026-10-24). This file writes no rules for:
- the `organization_id` tenant key and the composite foreign keys that carry it
- `current_organization(request)`
- the Organization model (M-1) and models M-6 to M-10
- the `org/<organization_id>/` evidence path prefix

ADR-0009 and `schema.md` used to put some of these in the Phase 4 tables. G-1 is resolved (architect 2026-12-29): ADR-0009 amendment 1 and `schema.md` 0.2 keep them out of Phase 4, and INV-34 states the rule.

**Precedence.** The spec brief is the contract-binding document (`architecture.md` header, design header). Scope says the brief wins where the two disagree. The brief itself says `docs/assessment_philosophy.md` wins methodology conflicts. That file was not reviewed (G-6). The sources set no order among the rest. Where they disagree, the rule says which source it follows, and the conflict is recorded in `standards-gaps.md`.

**Short names.** *arch* = `docs/specs/architecture.md`. *schema* = `docs/specs/schema.md`. *design* = `docs/specs/phase-4/phase-4-web-interface.md`. *brief* = `docs/specs/csflite-spec-brief.md`. *scope* = `docs/specs/phase-4/web-interface-scope.md`. *G-n* = a gap in `standards-gaps.md`.

---

## 1. Code organization

How the codebase is arranged. `architecture.md` §3 records what the stack is. This records how it must be laid out.

| ID | Convention | Applies to | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| CO-1 | Organization data (the SQLite file and evidence) **MUST** live under the host's `./var`, mounted at `/data`. It **MUST NOT** be written under the repository's `data/` | repo, local profile | The compose file bind-mounts `./var` at `/data`. `.gitignore` keeps `var/` out of git, but does not stop writes to `data/` | [P] | installed (in part): `tests/web/test_compose_data.py::test_var_is_mounted_at_data`. Writes to `data/` are not blocked | CONFIRMED | design §11 |
| CO-2 | **Approved (not derived, architect 2026-12-05).** Django code **MUST** live in `csflite/`. `csflite/` is the project package: settings, URLs, WSGI. Apps sit inside it, starting with `csflite/assessments/`, which holds its models, views, forms and templates. `manage.py` sits at the repo root. Test-only settings live in `csflite/settings_test.py` | repo | Plan check: the files exist and `manage.py check` passes | [P] | installed. The plan checks passed in steps 1 to 5 | CONFIRMED | ADR-0013. G-8 (layout part resolved) |
| CO-3 | Scoring **MUST** live only in `tools/assess_helpers.py`. Views **MUST** import and call it in-process. There **MUST NOT** be an HTTP boundary, a service wrapper, or a second scoring implementation, including in JavaScript | all code | Acceptance test: exports generated server-side, no scoring in the browser | [P] | installed. The exports read the saved Result, and nothing scores in the browser | CONFIRMED | design §2, §5, §16, §17. ADR-0005. AD-1. **Note (architect 2026-12-05):** `tools/report_helpers.py` sums raw, unformatted values from rows that `assess_helpers.py` has already scored: coverage %, coverage per CSF group and severity counts. That is reporting, not a second scoring implementation. ADR-0013. **Amended (architect 2026-12-30, CHK-0019 F-1, F-6):** one shared in-process module, `csflite/assessments/scoring.py`, **MAY** build the input rows, call `assess_helpers.py` and save the Result. It holds no scoring logic, and it is not a service wrapper. Multiplying a row's `score` by its `weight` to total it in `tools/report_helpers.py` is reporting |
| CO-4 | `tools/assess_helpers.py` **MUST NOT** change during Phase 4 | `tools/assess_helpers.py` | `git diff 20299b4 -- tools/assess_helpers.py` shows nothing. `20299b4` is the last commit that changed the file before Phase 4 (architect 2026-12-05) | [P] | installed. The plan gate `gate-baseline` runs the diff every round | CONFIRMED | design §17. scope §5 NG-8. ADR-0005. G-9 |
| CO-5 | Intake validation **MUST** live in the Django form and the import view. The unknown-subcategory check **MUST** stay in the scoring layer, not intake | views, forms | `ScopeForm` and `SectionForm` in `csflite/assessments/forms.py`, tested in `tests/web/test_scope_form.py` and `tests/web/test_answers.py`. Import acceptance test | [P] | installed (in part): the Scope and section forms. The import view is built in step 10 | CONFIRMED | design §14, §17. arch TB-8 |
| CO-6 | Before calling `generate_governance_assessement()`, the view **MUST** sort rows descending by `csf_subcategory_id`. It **MUST** take `csf_subcategory_name` from the loaded `csf_lookup.csv`. **Amended (architect 2026-12-30, CHK-0019 F-1):** the shared scoring module (CO-3) **MAY** do both for the view | results and export views | The web golden test. `test_generate_governance_assessement_preserves_input_order` pins the helper only. It cannot fail if the view skips the sort | [P] | installed. `tests/web/test_scoring_call.py` and `tests/web/test_web_golden_pipeline.py` check it byte for byte | CONFIRMED | design §5, §15, §17 |
| CO-7 | Reference data **MUST** be loaded once at boot from `CSFLITE_CSF_LOOKUP`. It **MUST NOT** be stored in the database | settings, boot | `tests/web/test_lookup.py::test_no_model_holds_reference_data` and `test_the_file_is_read_once` | [G] | installed | PARTIAL | design §8. ADR-0004. AD-6 |
| CO-8 | **Approved (not derived, architect 2026-10-24).** Environment variables **MUST** use the `CSFLITE_` prefix. `PORT` is the only exception in Phase 4. `DATABASE_URL` returns as an exception with Postgres in Phase 7 (ADR-0011) | settings | `tests/web/test_env_example.py::test_listed_variables_use_the_prefix`. Reviewer check against the design §9 table | [G] | installed (in part) | PARTIAL | Reason: every variable in design §9 follows this pattern, but no source states it as a rule. G-5 |
| CO-9 | Export files **MUST** be named `governance_assessment.csv` and `governance_heatmap.csv` | export route | Web golden test | [P] | installed. `tests/web/test_exports.py` and `tests/web/test_web_golden_pipeline.py` | CONFIRMED | design §13. brief §3 |
| CO-10 | Each `tools/x.py` **MUST** have a matching `tests/test_x.py`. **Approved (not derived, architect 2026-12-05):** web tests **MUST** live in `tests/web/`. A web test whose file name would repeat an existing test file **MUST** be named `test_web_<stub>.py` | `tools/`, `tests/` | *mechanism proposed*: reviewer check | [G] | unbuilt | PARTIAL | brief §5 Boundary Rules. Rewritten when Phase 4 ships (brief §12). ADR-0013. G-8 |
| CO-11 | Code **MUST** pass Black (line length 120), Ruff (`E, F, B, I, S, PT`, `E501` ignored) and Bandit (HIGH severity) | repo | CI workflow and pre-commit hooks | [P] | installed | CONFIRMED | arch §3 CI row. `pyproject.toml`. `.github/workflows/python-lint.yaml` |
| CO-12 | Every runtime package **MUST** be pinned to an exact version in `poetry.lock`. The base image **MUST** be pinned to a patch version (`python:3.12.15-slim`). Poetry and CI tools **MUST** be pinned, never `latest`. Django **MUST** stay on the 5.2 LTS line | `pyproject.toml`, `poetry.lock`, Dockerfile, CI | `poetry.lock`, which is tracked but also listed in `.gitignore`. Pinned pre-commit revisions. Poetry 2.4.3 is pinned in CI and in the Dockerfile | [P] | installed (in part) | PARTIAL | AD-11. arch §3, OI-13. G-4, G-7, G-24 |
| CO-13 | CSV exports **MUST** be written by `write_to_csv()` in `tools/global_helpers.py`. Another CSV writer **MUST NOT** be used. **Approved (not derived, architect 2026-12-30, CHK-0019 F-7):** the export **MUST** fix its column order in code. It **MUST NOT** rely on the key order of the stored JSON, which a database may not keep | export view | Web golden test | [P] | installed. `tests/web/test_exports.py` and `tests/web/test_web_golden_pipeline.py` | CONFIRMED | AD-10. design §8 |
| CO-14 | Every schema change **MUST** be a Django migration. Manual schema changes **MUST NOT** happen | migrations | *mechanism proposed*: CI runs `manage.py makemigrations --check` | [P] | unbuilt | PARTIAL | schema §4 |
| CO-15 | `templates/governance_checks_template.csv` **MUST** stay frozen. It changes only by regeneration from `csf_lookup.csv` | `templates/` | `test_lookup_ids_match_the_checklist_template`. It checks IDs only | [P] | installed | PARTIAL | ADR-0004. design §8. Brief §8 says otherwise: G-23 |
| CO-16 | There **MUST NOT** be a JavaScript framework, a build step, a `package.json` or `node_modules`. htmx **MAY** be added as one script tag, only when a page needs it | repo, image | *mechanism proposed*: CI check that no `package.json` exists | [P] | unbuilt | PARTIAL | AD-9. design §3, §7. scope |
| CO-17 | Application code **MUST NOT** call a cloud provider API or branch on the provider. Phase 4 ships no cloud SDK. From Phase 7 (ADR-0011), cloud SDKs are reached only through `django-storages` | application code | *mechanism proposed*: Ruff `TID251` banning `boto3` imports in application code | [P] | unbuilt | PARTIAL | design §4, §11. ADR-0006, ADR-0011 |
| CO-18 | There **MUST NOT** be background jobs, task queues, Redis or Celery | dependencies | *mechanism proposed*: reviewer check of `poetry.lock` | [G] | unbuilt | PARTIAL | design §3 |
| CO-19 | Until the CLI is deleted (design §15 step 3), `tools/` modules **MUST NOT** import from `tools/governance_check.py` | `tools/` | *mechanism proposed*: Ruff `TID251` banning that module | [P] | unbuilt | PARTIAL | brief §5 Boundary Rules |
| CO-20 | **Approved (not derived, architect 2026-11-08).** Every environment variable the code reads **MUST** be listed in `.env.example` | settings, repo | `tests/web/test_env_example.py` compares the variables read in code with `.env.example`. pytest runs it in CI | [P] | installed | CONFIRMED | Reason: design §9 lists the variables, but no file or check keeps the code and the list in step. From jig `lean-security` LS-14 |

---

## 2. Invariants

Rules the system must not violate. Each needs a mechanism and a locus, or it is a wish.

The template's tenant rows (tenant identity from the session, tenant scoping in the query layer) are left out. Tenancy is a later phase. See Scope.

### Input at the boundary

| ID | Invariant | Scope | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| INV-1 | A response **MUST** be exactly `Yes`, `Partial` or `No`. Case-sensitive, no synonyms. The questionnaire **MUST NOT** complete with an unanswered question. A response **MUST NOT** be defaulted | questionnaire, import | `test_generate_governance_assessement_rejects_blank_response`. `tests/web/test_answers.py` (the section form). `tests/web/test_response_model.py` (the model and a database check constraint refuse other values) | [P] | installed (in part): the scoring guard, the section form and the Response model. The import is built in step 10 | CONFIRMED | brief §3 Design Rules. design §14, §16, §17 |
| INV-2 | An import **MUST** contain each of the 25 subcategories exactly once. An unknown ID **MUST** be rejected by the scoring guard. A rejected import **MUST** leave no assessment row. Its error **MUST** name the offending subcategories | `/assessments/import` | `test_generate_governance_assessement_rejects_unknown_subcategory`. Import acceptance test | [P] | installed (scoring guard). Import test unbuilt | CONFIRMED | design §14, §17. arch TB-8. G-11 |
| INV-3 | An evidence file **MUST** have one of nine extensions: `pdf`, `png`, `jpg`, `jpeg`, `docx`, `xlsx`, `pptx`, `csv`, `txt`. It **MUST NOT** exceed 25 MB (26,214,400 bytes). A rejected file **MUST** leave the section's answers in place | evidence upload | Upload acceptance test | [P] | unbuilt | PARTIAL | design §8, §17. arch TB-6. schema M-4. Checks beyond the extension are open: OI-6 |
| INV-4 | `Response.csf_subcategory_id` **MUST** be validated against `csf_lookup.csv` by the application | Response | **Approved (architect 2026-12-29, CHK-0017 F-4).** A field validator on `Response.csf_subcategory_id`. `Response.save()` runs `full_clean()` on every save, so every write is checked. Every route, the step 10 import included, **MUST** write Responses through `save()`. Queryset `update()`, `bulk_create()` and `bulk_update()` **MUST NOT** write Responses. This is in addition to the scoring-layer check that CO-5 keeps. The section form also reads only its own lookup IDs. `tests/web/test_response_model.py`, `tests/web/test_answers.py`. `tests/web/test_response_writes.py` scans `csflite/` and fails on a Response write that skips `save()` (CHK-0018 F-2) | [P] | installed | CONFIRMED | schema M-3. CHK-0017 F-4 |

### Scoring and results

| ID | Invariant | Scope | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| INV-5 | Weights **MUST** come only from `csf_lookup.csv`. Severity **MUST** come from coverage alone. Gap **MUST** be computed from unformatted `score` and `weight`. Decimal outputs **MUST** be strings with 2 decimal places | scoring | `tests/test_assess_helpers.py` | [P] | installed | CONFIRMED | brief §3 Design Rules. ADR-0003. AD-7 |
| INV-6 | Evidence **MUST NOT** affect scoring. Attaching or removing a file **MUST NOT** change a score or a response | scoring, evidence | Web golden test run with evidence attached | [P] | unbuilt | CONFIRMED | ADR-0003. design §8, §17 |
| INV-7 | A Result **MUST** require all 25 responses answered | Result | Scoring guard for blank responses. For missing rows: a count in the scoring call (`tests/web/test_scoring_call.py`, F-11) | [P] | installed | CONFIRMED | schema M-3. design §14. G-19, resolved 2026-12-30 |
| INV-8 | A `Result` row **MUST NOT** be updated after it is written. It **MUST** store `lookup_digest`, the SHA-256 of `csf_lookup.csv` as loaded at boot. A past result **MUST NOT** change when the lookup is reweighted | Result | `tests/web/test_reweighting.py`. Model code refuses an update (`tests/web/test_result_model.py`) | [P] | installed | CONFIRMED | design §8, §17. schema M-5. arch TB-7. G-3 and G-12, resolved 2026-12-29 (INV-33) |
| INV-9 | Web CSV exports **MUST** be byte-identical to `tests/fixtures/golden/` for the same responses. They **MUST NOT** carry `notes` or evidence columns. This match gates deleting the CLI | export route | `tests/test_golden_pipeline.py` for the scoring code. `tests/web/test_web_golden_pipeline.py` for the web exports (ADR-0013) | [P] | installed | CONFIRMED | AD-10. design §8, §15, §17 |
| INV-10 | `data/csf_lookup.csv` **MUST** pass `tests/test_csf_lookup_data.py` | `data/csf_lookup.csv` | `tests/test_csf_lookup_data.py` | [P] | installed | CONFIRMED | arch TB-7. A bad file at boot stops the app: F-9 (G-18). Covers the shipped file only. A file the operator sets in `CSFLITE_CSF_LOOKUP` is the operator's responsibility (architect 2026-12-29, CHK-0014 F-3) |
| INV-27 | Every `csf_subcategory_id` in reference data **MUST** be validated against NIST CSWP 29 before it is added | `data/csf_lookup.csv` | `tests/test_csf_lookup_data.py` checks the ID format (`ID_PATTERN`), and that every ID is in `tests/fixtures/cswp29/subcategory_ids.csv`, the 106 subcategory IDs from CSWP 29 Appendix A | [P] | installed | CONFIRMED | brief §3 Design Rules. Fixture built 2026-12-23 (plan phase4-web-interface, decision 20). Covers the shipped file only. A file the operator sets in `CSFLITE_CSF_LOOKUP` is the operator's responsibility (architect 2026-12-29, CHK-0014 F-3) |

### Evidence files

| ID | Invariant | Scope | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| INV-11 | Evidence **MUST** download only through the application view, streamed with `Content-Disposition: attachment`. There **MUST NOT** be a public media URL, a signed URL, or a redirect to storage. WhiteNoise **MUST NOT** serve the evidence directory | `/assessments/<id>/evidence/<evidence_id>` | Download acceptance test | [P] | unbuilt | CONFIRMED | design §8, §17. arch TB-5 |
| INV-12 | A stored evidence key **MUST** use a random name. The original filename **MUST NOT** appear in the key. It is stored only in `Evidence.original_filename` | evidence storage | *mechanism proposed*: a test on the key format | [P] | unbuilt | PARTIAL | design §8. schema M-4. The two disagree on the rest of the path: G-2 |
| INV-13 | Removing evidence **MUST** be a POST. It **MUST** delete the stored file and the row | `/assessments/<id>/evidence/<evidence_id>/delete` | *mechanism proposed*: a test that the file is gone from storage | [P] | unbuilt | PARTIAL | design §8, §13. schema M-4. G-11 |

### Configuration and access

| ID | Invariant | Scope | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| INV-14 | The app **MUST** exit with an error, not a warning, when: (a) `CSFLITE_SECRET_KEY` is unset; (b) `CSFLITE_PUBLIC=true` and `CSFLITE_PASSWORD` is unset; (c) `CSFLITE_ALLOWED_HOSTS` goes beyond `localhost,127.0.0.1` and `CSFLITE_PUBLIC` is not `true` | startup | `tests/web/test_config.py` for (a). `tests/web/test_guards.py` for (b) and (c) | [P] | installed | PARTIAL | design §9, §10, §17. ADR-0007. The storage guard is Phase 7 (ADR-0011) |
| INV-15 | The local compose file **MUST** publish the port on `127.0.0.1` only. The local profile **MUST** answer on `localhost` and `127.0.0.1`, with `PORT` unset and set. A request whose `Host` is not in `CSFLITE_ALLOWED_HOSTS` **MUST** get Django's 400 | local profile | `tests/web/test_compose.py::test_compose_publishes_on_loopback_only`. Host tests in `tests/web/test_health.py`. Port checks in `smoke.py 2` | [P] | installed | CONFIRMED | design §10, §11, §17. ADR-0007. arch TB-1 |
| INV-16 | Deferred to Phase 7 with the DigitalOcean environment template (ADR-0011). The template is to set `CSFLITE_PUBLIC=true` and `CSFLITE_ALLOWED_HOSTS` to the App Platform domain | Phase 7 hosted profile | Template acceptance test | [P] | unbuilt | CONFIRMED | design §11. ADR-0007, ADR-0011 |
| INV-17 | With `CSFLITE_PUBLIC=true`, every page **MUST** require a signed-in session. Middleware checks it. **Approved (not derived, architect 2026-10-24):** `/login` is the only route exempt. **Amended (architect 2026-12-23, G-10):** `/healthz` is exempt too. **Amended (architect 2026-12-29, CHK-0013 F-1):** `/static/` is exempt too, so the login page can load its stylesheet. It serves only the app's own static files, never evidence (INV-11) | public mode | `tests/web/test_login.py::test_every_page_redirects_to_login`, `tests/web/test_assessment_pages.py::test_pages_refuse_a_request_with_no_session`, `tests/web/test_answers.py::test_section_post_with_no_session_saves_nothing`, `tests/web/test_static.py`, `tests/web/test_exports.py::test_an_export_with_no_session_goes_to_login`. Each later step adds its routes | [P] | installed (routes built so far) | PARTIAL | AD-12. design §8 ("the same access control as every other page"), §10. ADR-0007. Reason for the exemption: the login page cannot require a login, and no source lists exemptions. `/healthz` is exempt so the container health check needs no password (G-10, resolved). Password check: INV-31 (OI-3). Cookie flags and lifetime: INV-32 (OI-4). Login rate limit: §6 (OI-5). G-7 |
| INV-18 | Secret values **MUST** come only from the environment: `CSFLITE_SECRET_KEY`, `CSFLITE_PASSWORD`. Phase 7 adds its storage and database credentials to this list (ADR-0011). **Approved (not derived, architect 2026-10-24):** they **MUST NOT** appear in git history | repo | Ruff `S105` to `S107`, through the `S` rule set. Source only. `gitleaks` scans the full git history in CI (`.github/workflows/security.yaml`) | [P] | installed (in part) | PARTIAL | arch §6 ("Environment only"). design §9. Reason for the history clause: a secret removed from source stays readable in history. G-15. TD-3 in `docs/development_roadmap.md`, closed 2026-12-24. **Approved (not derived, architect 2026-11-08):** the `gitleaks` mechanism comes from jig `lean-security` LS-13 |
| INV-19 | **Approved (not derived, architect 2026-10-24).** `CsrfViewMiddleware` **MUST** stay enabled for every POST route | all POST routes | `tests/web/test_login.py::test_csrf_middleware_is_on`. CSRF refusal tests for `/login`, `/logout`, `/assessments/new` and the section POST (`tests/web/test_answers.py::test_section_post_needs_a_csrf_token`) | [P] | installed | PARTIAL | Reason: design §7 picks Django partly for CSRF, but no source requires it, and public mode is reachable over a network with a session cookie. G-13 |
| INV-20 | **Approved (not derived, architect 2026-10-24).** The app **MUST** refuse to start when `CSFLITE_DEBUG` is on and `CSFLITE_PUBLIC=true` | startup | `tests/web/test_guards.py::test_debug_in_public_mode_refuses_to_start` | [P] | installed | PARTIAL | Reason: debug pages show settings and stack traces on a public domain, and no source forbids the pairing. G-14 |
| INV-30 | With `CSFLITE_PUBLIC=true` the app **MUST** redirect plain HTTP requests to HTTPS, except `/healthz`; mark the session and CSRF cookies `Secure`; send HSTS with `max-age=31536000`, without `includeSubDomains` or `preload`; and treat a request as HTTPS only when `X-Forwarded-Proto: https` is set. With `CSFLITE_PUBLIC` unset, none of these apply | public mode | `tests/web/test_https.py` | [P] | installed | PARTIAL | design §10, §17. ADR-0011. G-25 |
| INV-31 | **Approved (not derived, architect 2026-12-28).** In public mode the app **MUST** read the password from `CSFLITE_PASSWORD` at startup and keep it only in memory. `/login` **MUST** compare the submitted value with Django's `constant_time_compare`. A right password **MUST** start a new session ID. The password value **MUST NOT** appear in logs (INV-18, §4) | `/login`, public mode | `tests/web/test_login.py` (right and wrong passwords, `constant_time_compare`, new session ID, canary-password log test) | [P] | installed | PARTIAL | design §9, §10. Reason: design §9 says the password comes from the environment but not how it is checked. A stored hash was rejected: the secret key sits in the same environment, so it adds setup work and little protection. OI-3, resolved |
| INV-32 | **Approved (not derived, architect 2026-12-28).** In public mode the session cookie **MUST** be `HttpOnly` with `SameSite=Lax` (`Secure` is INV-30). A session **MUST** last 12 hours from sign-in, **MUST NOT** be extended by activity, and **MUST** survive a container restart. The CSRF cookie keeps Django's defaults, plus `Secure` (INV-30) | public mode | `tests/web/test_login.py` (cookie settings, 12-hour session, sessions in the database) | [P] | installed | PARTIAL | design §10 (Django session cookie). Reason: no source states the flags or lifetime, and a password on a network needs them. 12 hours covers a working day and limits how long a stolen cookie works. Lax plus CSRF (INV-19) is enough for one operator. OI-4, resolved |
| INV-35 | **Approved (not derived, architect 2026-12-29, CHK-0015 F-7).** The organization name of every assessment **MUST** be 1 to 200 characters after trimming spaces. Every route that creates an assessment **MUST** check it: the Scope screen in a Django form (CO-5), and the CSV import (step 10) in the import view. A rejected name **MUST** create no assessment. **Amended (architect 2026-12-29, CHK-0016 F-5):** the limit covers every route, not only the Scope screen | `/assessments/new`, `/assessments/import` | `tests/web/test_scope_form.py` | [P] | installed (in part): the Scope screen. The import is built in step 10 | CONFIRMED | Reason: the name is confidential data, and no rule limited its size. The Scope screen is the first form that writes a model, so it sets the pattern for step 6 |
| INV-36 | **Approved (not derived, architect 2026-12-29, CHK-0017 F-5).** A response's notes **MUST** be at most 10,000 characters. Every route that writes notes **MUST** check it at intake (CO-5): the section screens in the Django form, and the CSV import (step 10) in the import view. The model refuses a longer note too, as a second check. A rejected note on a section screen **MUST** save nothing from that section. A rejected note in an import **MUST** create no assessment, and the error **MUST** name the subcategory. **Amended (architect 2026-12-29, CHK-0018 F-1):** the import checks in its own view, like INV-35 | section screens, `/assessments/import` | `tests/web/test_answer_review_fixes.py` | [P] | installed (in part): the section screens and the model's second check. The import view is built in step 10 | CONFIRMED | Reason: notes are confidential free text, and no rule limited their size. Same pattern as INV-35 |

### Data model

| ID | Invariant | Scope | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| INV-21 | Primary keys **MUST** be UUIDs. Timestamps **MUST** be timezone-aware UTC | Assessment, Response, Evidence, Result | `tests/web/test_assessment_model.py` and `tests/web/test_response_model.py` (UUID key, UTC time). `tests/web/test_result_model.py`. `USE_TZ = True` | [P] | installed (in part): Assessment, Response and Result. Evidence unbuilt | PARTIAL | schema §2 |
| INV-22 | Deleting an Assessment **MUST** cascade to its Responses and Results. Deleting a Response **MUST** cascade to its Evidence rows, and the app **MUST** delete the stored files | Assessment, Response, Evidence, Result | A delete test per relation. Assessment to Response: `tests/web/test_response_model.py::test_deleting_an_assessment_deletes_its_responses`. Assessment to Result: `tests/web/test_result_model.py::test_deleting_an_assessment_deletes_its_results` | [P] | installed (in part): Assessment to Response and to Result. Evidence (step 9) unbuilt | PARTIAL | schema §2 (M-2, M-3, M-4 relations) |
| INV-23 | SQLite foreign key enforcement **MUST** be on | local profile | `tests/web/test_database.py::test_sqlite_foreign_keys_are_on` | [P] | installed | UNVERIFIED | schema §4 |
| INV-33 | **Approved (not derived, architect 2026-12-29, G-12).** An Assessment created on the Scope screen **MUST** start as `draft`. Its first saved answer **MUST** set `in_progress`. Next on the last section with all 25 answered **MUST** set `completed`, set `completed_at` and write one Result. An import **MUST** be saved as `completed` with its Result. A completed assessment **MAY** be edited: a saved change **MUST** set it back to `in_progress`, and finishing again **MUST** write a new Result. Old Results **MUST** be kept. The Results screen **MUST** show the newest Result, or, with none, say the assessment is not finished and link to the first section with a blank. **Amended (architect 2026-12-29, CHK-0017 F-3):** a saved change means a changed answer or note. Saving a section with nothing changed **MUST NOT** change the status or `completed_at`. Reopening **MUST** clear `completed_at`, and finishing again **MUST** set it. **Amended (architect 2026-12-29, CHK-0018 F-3):** Next on the last section of a completed assessment with nothing changed **MUST NOT** write a new Result. It opens the Results screen, which shows the newest Result | Assessment, Result | `test_a_new_assessment_is_a_draft` and the Scope tests. `tests/web/test_answers.py` and `tests/web/test_answer_review_fixes.py` (first answer, reopening, no change). `tests/web/test_results_page.py` (completion). *mechanism proposed* for the import: page tests | [P] | installed (in part): the draft start, the first answer, reopening and completion. The import is built in step 10 | PARTIAL | schema M-2, M-5. INV-8. Reason: no source said when status changes. An assessor who finds a mistake can fix it without retyping, and past Results stay unchanged. G-12 and G-3, resolved. Many Results per assessment follows schema M-5 (G-3) |
| INV-34 | **Approved (not derived, architect 2026-12-29, G-1).** Phase 4 models **MUST NOT** carry `organization_id`, composite foreign keys or an Organization row. The tenancy phase adds them | Assessment, Response, Evidence, Result | `test_no_tenancy_fields` in `tests/web/test_assessment_model.py` and `tests/web/test_response_model.py`. `test_no_tenancy_fields` in `tests/web/test_result_model.py` | [P] | installed (in part): Assessment, Response and Result. Later models unbuilt | PARTIAL | scope NG-2. design §3. ADR-0009 amendment 1. schema.md 0.2. G-1, resolved |

### Delivery

| ID | Invariant | Scope | Enforcement mechanism | Locus | Install status | Status | Evidence |
|---|---|---|---|---|---|---|---|
| INV-24 | A change **MUST** pass Black, Ruff, Bandit and pytest in CI before merge | pipeline | `.github/workflows/python-lint.yaml` runs on every PR. Whether a branch rule requires it is not visible in the repo | [P] | installed | UNVERIFIED | arch §3 CI row. `AGENTS.md`. G-16 |
| INV-25 | Migrations **MUST** run as an explicit release command. They **MUST NOT** run on app boot | container, release | `tests/web/test_database.py::test_no_code_calls_migrate` and `test_starting_the_app_runs_no_migrations`. `tests/web/test_compose_data.py::test_compose_does_not_run_migrations` | [G] | installed | PARTIAL | design §4, §12. schema §4 |
| INV-26 | The container **MUST** be multi-stage, run as a non-root user, and leave Poetry out of the runtime layer. Gunicorn **MUST** bind `0.0.0.0:$PORT` with one worker. `HEALTHCHECK` **MUST** target `/healthz`. **Approved (not derived, architect 2026-12-23, G-10):** it **MUST** send a `Host` taken from `CSFLITE_ALLOWED_HOSTS`, and `/healthz` **MUST** return `ok` without touching the database. Logs **MUST** go unbuffered to stdout | Dockerfile | *mechanism proposed*: reviewer checklist against design §12 | [G] | installed (in part): `smoke.py 2` checks the non-root user, no Poetry and stdout logs. The rest is the reviewer checklist | PARTIAL | design §4, §12. AD-3. arch §3. What `/healthz` checks, and under which `Host`: G-10, resolved 2026-12-23. Reason for the approved clauses: a network run allows the operator's domain only, so a probe of `localhost` gets a 400, and the health check must not fail when only the database does |
| INV-28 | **Approved (not derived, architect 2026-11-08).** A change **MUST NOT** merge with a dependency that has a known vulnerability | pipeline | `osv-scanner` runs in CI and fails on any known vulnerability (`.github/workflows/security.yaml`) | [P] | installed | CONFIRMED | Reason: CO-12 pins versions, and Bandit scans source only. From jig `lean-security` LS-18. **Amended (architect 2026-12-28, CHK-0011 F-9):** any known vulnerability fails, not only a critical one |
| INV-29 | **Approved (not derived, architect 2026-11-08).** A report, export or document **MUST NOT** claim that an organization is compliant or certified. CSFLite measures coverage only | reports, docs, exports | *mechanism proposed*: a scan of generated reports and exports for claims that an organization is compliant or certified. It does not scan `docs/`, where the HIPAA and SOC 2 templates and this file use the words as subject matter | [P] | unbuilt | PARTIAL | Reason: the philosophy doc and ADR-0001 say coverage is not compliance, but no rule or check states it here. From jig `lean-security` LS-3 |

**Subtraction note.** INV-11 and CO-16 hold partly by absence. There is no media URL route and no `package.json`. A path that does not exist cannot regress. Keep it that way.

---

## 3. Failure semantics

What the system does when something breaks. Per-service failure behavior lives in `integrations.md`, which is not written yet. This is system-level.

| ID | Failure mode | Trigger | Detection | Behavior | User-visible result | Recovery | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| F-1 | Auth provider unreachable | n/a. Phase 4 has no external auth provider. The password comes from the environment | n/a | n/a | n/a | n/a | CONFIRMED | design §10 |
| F-2 | Database unreachable | | | UNSPECIFIED | | | UNSPECIFIED | No source. G-17 |
| F-3 | Object storage unreachable or slow. Deferred to Phase 7 (ADR-0011) | | | n/a | | | n/a | ADR-0011. G-17 |
| F-4 | Unhandled exception in a view | | | UNSPECIFIED | Error page content not stated | | UNSPECIFIED | `CSFLITE_DEBUG` defaults off (design §9). G-17. **Approved (not derived, architect 2026-11-08):** a test forces a failure in a view and checks that the response body holds no stack trace (jig `lean-security` LS-15) |
| F-5 | Required setting missing, or settings contradict each other | Startup | Startup guard | fail-closed | Container does not start | Fix the environment and restart | CONFIRMED | design §9, §10. INV-14 |
| F-6 | Unanswered or invalid response | Form submit | Form validation | fail-closed | The form blocks progress. Nothing is defaulted | Answer the question | CONFIRMED | design §16, §17 |
| F-7 | Import fails validation | Import submit | Form rules, then scoring guards | fail-closed | Error names the offending subcategories. No assessment is created | Fix the CSV and import again | CONFIRMED | design §14 |
| F-8 | Evidence rejected (extension or size) | Upload | Form validation | fail-closed for the file | Form error. The section keeps its answers | Choose another file | CONFIRMED | design §8 |
| F-9 | `csf_lookup.csv` missing, unreadable or invalid at boot. Invalid means it fails the file's own checks: header, 25 rows, no empty cell, well-formed and unique IDs, the right function, a positive weight. The template ID match and the CSWP 29 ID list (INV-27) run in the test suite, outside the image (architect 2026-12-29, CHK-0013 F-2). Those two checks cover the shipped file only. A file the operator sets is the operator's responsibility (CHK-0014 F-3) | Boot | Startup check of the file at `CSFLITE_CSF_LOOKUP` | fail-closed | The app does not start. The error names the path it tried and the setting `CSFLITE_CSF_LOOKUP`. A bad file also stops `migrate`, every other management command and the image build's `collectstatic` (architect 2026-12-29, CHK-0014 F-4) | Fix the file, or set `CSFLITE_CSF_LOOKUP` to a good file, and restart | CONFIRMED | **Approved (not derived, architect 2026-12-28).** arch TB-7. G-18. The path stays a setting (G-26) |
| F-10 | Container restarts during an export | Restart | none | degrade | The temporary export file is lost | Request the export again | CONFIRMED | design §11 |
| F-11 | Results requested with fewer than 25 answers | Results view. Next on the last section | The scoring call counts the answered rows before it scores. The scoring guard catches blanks (design §14) | fail-closed | No Result is written. The answers stay saved. The screen says the assessment is not finished and links to the first section with a blank. With an older Result, it shows the newest one (INV-33). With all 25 answered and no Result, the screen says all are answered and links to the last section (architect 2026-12-30, CHK-0019 F-5). An export of an assessment with no Result returns 404. Otherwise it sends the newest one (architect 2026-12-30, CHK-0020 F-4) | Answer the blank questions, then press Next on the last section | CONFIRMED | **Approved (not derived, architect 2026-12-30).** schema M-3. design §14. G-19 |
| F-12 | Wrong or blank password on `/login` | Login submit | Password check (INV-31) | fail-closed | The login form is shown again with "Wrong password.", status 200. No session is created | Try again. Each failure counts toward the `/login` limit in §6 | CONFIRMED | **Approved (not derived, architect 2026-12-28).** The app logs "login failed" without the typed value (INV-18, §4). OI-3, OI-5 |

**Behavior vocabulary** — `fail-closed` / `fail-open` / `degrade` / `retry` / `queue` / `UNSPECIFIED`.

No security-relevant path is declared fail-open. The local profile has no login by decision (AD-5, ADR-0007). That is not a fail-open path.

---

## 4. Error and logging posture

| Concern | Rule | Enforcement | Status | Evidence |
|---|---|---|---|---|
| Error detail returned to client | A rejected import **MUST** name the offending subcategories. Other error detail is not stated | Import acceptance test | PARTIAL | design §14 |
| Stack traces in responses | `CSFLITE_DEBUG` **MUST** default to off | Settings default. *Mechanism proposed:* a test forces a view failure and checks the response body for a stack trace | PARTIAL | design §9. Debug on a public deployment: INV-20, G-14. **Approved (not derived, architect 2026-11-08):** the test comes from jig `lean-security` LS-15 |
| Secrets or tokens in logs | **Approved (not derived, architect 2026-10-24).** Logs **MUST NOT** contain the value of any secret listed in INV-18 | *mechanism proposed*: reviewer check | PARTIAL | Reason: arch §6 lists five secrets, and no rule keeps them out of stdout. G-20 |
| PII in logs | **Approved (not derived, architect 2026-10-24).** Logs **MUST NOT** contain response values, notes, assessment labels, organization names or original filenames | Tests use marker values such as `canary-...@test` in responses and notes, and fail if a marker appears in captured logs: `tests/web/test_assessment_pages.py` (organization name), `tests/web/test_answers.py` (notes and response values). Smoke step 6 checks the container logs. Later flows add theirs | PARTIAL | Reason: arch §6 rates all of these confidential. G-20. **Approved (not derived, architect 2026-11-08):** the canary-marker test replaces the reviewer check, from jig `lean-security` LS-17 |
| Tenant id in log context | n/a. Tenancy is a later phase | none | n/a | Scope |
| Log destination | Logs **MUST** go unbuffered to stdout. No log files, no rotation | INV-26, which has a proposed mechanism only | PARTIAL | design §4, §12. ADR-0006 |
| Log retention | Not stated. It depends on the operator's platform | none | UNSPECIFIED | G-20 |

---

## 5. Environment matrix

| Environment | Purpose | Data | Auth posture | Publicly reachable | Deploy trigger | Status | Evidence |
|---|---|---|---|---|---|---|---|
| local | The operator runs real assessments on their own machine | production (organization data) | No login. `CSFLITE_PUBLIC` unset | No. Port published on `127.0.0.1` only | The operator runs `docker compose up` | CONFIRMED | design §1, §10, §11. ADR-0007 |
| preview | Not defined | UNSPECIFIED | UNSPECIFIED | UNSPECIFIED | UNSPECIFIED | UNSPECIFIED | No source. G-21 |
| staging | Not defined | UNSPECIFIED | UNSPECIFIED | UNSPECIFIED | UNSPECIFIED | UNSPECIFIED | No source. G-21 |
| network run (operator-deployed) | The operator serves the app from a network or cloud account they control | UNSPECIFIED | One password and a session. `CSFLITE_PUBLIC=true`. HTTPS required through the operator's TLS proxy (INV-30) | As the operator chooses | The operator's own. Migrations run as a release command | PARTIAL | design §10, §11, §12. ADR-0011. G-21 |
| ci | Lint and tests | synthetic (golden fixtures, inline test data) | n/a | n/a | Every pull request and every push to `master` | CONFIRMED | `.github/workflows/python-lint.yaml`. `AGENTS.md` |

**Data vocabulary** — `synthetic` / `anonymized` / `production-copy` / `production` / `UNSPECIFIED`.

A network run can be publicly reachable, and its data class is not stated. That is the pairing to look for. See G-21.

---

## 6. Rate and resource limits

| Scope | Limit | Enforcement point | Status | Evidence |
|---|---|---|---|---|
| Unauthenticated endpoints | **Approved (not derived, architect 2026-12-28).** `/login` **MUST** accept at most 10 wrong passwords per minute, counted across the whole app. After that, every POST to `/login` **MUST** get HTTP 429 until the minute ends, without checking the password. The count is kept in Django's in-memory cache and resets on restart | Login view. Django local-memory cache, valid because the app runs one Gunicorn worker (AD-3) | PARTIAL | Reason: one password on a network is open to guessing. Behind the operator's proxy every visitor has the same address, and a forwarded address can be faked, so a per-visitor limit can be dodged. Accepted cost: an attacker guessing nonstop can keep the operator out, one minute at a time. Mechanism: `tests/web/test_login.py::test_the_11th_wrong_password_in_a_minute_gets_429` and the other limit tests. OI-5, resolved |
| Authenticated endpoints | Not stated. One operator | none | UNSPECIFIED | No source |
| Expensive operations | One Gunicorn worker. **Approved (not derived, architect 2026-12-29, G-22).** The Gunicorn request timeout **MUST** be 120 seconds | Gunicorn command in the Dockerfile | PARTIAL | AD-3. design §4. Reason: the default 30 seconds can cut off a 25 MB upload on a slow link. G-22, resolved |
| Upload size | 25 MB per evidence file. **Approved (not derived, architect 2026-12-29, G-22).** A response **MUST NOT** have more than 10 evidence files. An import CSV **MUST NOT** exceed 1 MB (1,048,576 bytes). Django's upload memory settings (`FILE_UPLOAD_MAX_MEMORY_SIZE`, `DATA_UPLOAD_MAX_MEMORY_SIZE`) **MUST** keep their defaults (2.5 MB). Larger uploads go to a temporary file | Form validation | PARTIAL | design §8. schema M-4. Reason: one operator with a few assessments. The import file is 25 rows, so 1 MB leaves room for long notes. G-22, resolved |
| Query result size / pagination | **Approved (not derived, architect 2026-12-29, G-22).** The assessment list at `/` has no pagination in Phase 4. It **MUST** list newest first | Assessment list view | PARTIAL | design §13. Reason: one operator with a few assessments. G-22, resolved |

`routes.md` is not written yet.

---

## 7. Coverage

| Measure | Count |
|---|---|
| Code conventions declared | 20 (17 derived, 3 approved but not derived: CO-2, CO-8, CO-20) |
| With a named mechanism | 14 from the sources or the repo. 6 more with a mechanism proposed only |
| Invariants declared | 36 (26 derived, 10 approved but not derived: INV-19, INV-20, INV-28, INV-29, INV-31, INV-32, INV-33, INV-34, INV-35, INV-36). INV-16 is deferred to Phase 7 (ADR-0011). INV-17, INV-18 and INV-26 also carry approved clauses. 2 logging rules in §4 are approved too. INV-28 and INV-29 are approved too (2026-11-08). The same approval covers the mechanisms added to INV-18, F-4 and 2 rows in §4. INV-30 derives from ADR-0011 (2026-11-22). INV-31 and INV-32 are approved 2026-12-28 (OI-3, OI-4). INV-33 and INV-34 are approved 2026-12-29 (G-12, G-1). INV-35 is approved 2026-12-29 (CHK-0015 F-7). INV-36 and the INV-4 mechanism are approved 2026-12-29 (CHK-0017 F-5, F-4), and amended the same day (CHK-0018 F-1, F-2). INV-33 is amended twice (CHK-0017 F-3, CHK-0018 F-3). Nothing is left Proposed |
| With a named mechanism | 32 from the sources or the repo. 4 more with a mechanism proposed only |
| With a locus assigned | 36 |
| Install status: installed | 43. 14 code conventions (CO-1, CO-2, CO-3, CO-4, CO-5, CO-6, CO-7, CO-8, CO-9, CO-11, CO-12, CO-13, CO-15, CO-20) and 29 invariants (INV-1, INV-2, INV-4, INV-5, INV-7, INV-8, INV-9, INV-10, INV-14, INV-15, INV-17 to INV-28, INV-30 to INV-36). 15 of them only in part (CO-1, CO-5, CO-8, CO-12, INV-1, INV-2, INV-17, INV-18, INV-21, INV-22, INV-26, INV-33, INV-34, INV-35, INV-36). Install status is updated at the end of each step, for every row (architect 2026-12-29, CHK-0015 F-6, CHK-0016 F-1) |
| Install status: proven | 0 |
| Failure modes with defined behavior | 8 of 12 (F-5 to F-12, with F-11 approved 2026-12-30). F-1 is n/a. F-3 is n/a until Phase 7 (ADR-0011). 2 UNSPECIFIED (F-2, F-4) |
| Security-relevant paths failing open | 0 declared. F-9 (reference data) and F-12 (login) are fail-closed |

Counts only. Coverage and sequencing stay on separate axes.

---

## 8. Open items

Recorded in `standards-gaps.md`: conflicts between sources, decisions without an ADR, silent areas, and the open items already listed in `architecture.md` §8 and `schema.md` §6.
