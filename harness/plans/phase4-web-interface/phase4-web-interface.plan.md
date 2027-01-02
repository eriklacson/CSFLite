---
plan: phase4-web-interface
scope_doc: docs/specs/phase-4/web-interface-scope.md
status: approved
round_limit: 5
---

# Plan phase4-web-interface — Phase 4 Web Interface

## What this plan delivers

Replace the CSFLite CLI with a web application that ships as one container image the operator runs themselves (scope §1).

## The approach in plain words

- **Infrastructure first.** Step 1 is housekeeping. Step 2 puts an empty Django app in a container. Every later step adds to that same running app.
- **Authentication next.** Step 3 adds the database and the public-mode login before any screen is built.
- **Mock UX next.** Step 4 ports the prototype's three screens into the app: Scope, Questionnaire and Results. They show the prototype's own content and save nothing.
- **Each feature replaces one mock piece.** Steps 5 to 8 each delete one named piece of the mock and put working code in its place. Step 8 deletes the last piece and the mock module.
- **Screens the prototype lacks are built new.** The prototype has no assessment list, evidence upload, import page or login. Those are built in their own steps and replace nothing.
- **Small steps.** Each step is one pull request with a demo. A smoke script proves each demo in the container.
- **Security from the start.** The step 2 container is already hardened (INV-26). Step 2 also adds the CI security scans. Step 11 adds the CI rule checks and the end-to-end run.
- **HTTPS rules ship with the login.** Step 3 builds the public-mode login and its HTTPS rules together (INV-30). Public mode never exists over plain HTTP. From step 3, logging in to public mode in a browser needs a TLS proxy in front. Local mode is unaffected.
- **The CLI goes last.** Step 12 deletes it only after all three parity tests pass (T-59, T-68, T-74).

## Decisions taken

Decisions 1 to 22 were taken by the architect on 2026-12-05. Decisions 23 and 24 were taken by the architect on 2026-12-23.

1. **Layout (G-8, CO-2).** Django code lives in `csflite/`. `csflite/` is the project package: settings, URLs, WSGI. Apps sit inside it, starting with `csflite/assessments/`, which holds its models, views, forms and templates. `manage.py` sits at the repo root.
2. **Web tests (G-8, CO-10).** Web tests live in `tests/web/`. A web test whose file name would repeat an existing test file is named `test_web_<stub>.py`.
3. **Web parity test.** It lives in `tests/web/`, not in `tests/test_golden_pipeline.py`. Scope SC-2 is updated to say so. `tests/test_golden_pipeline.py` stays: it tests the scoring code directly.
4. **Python naming rules beyond Black and Ruff (rest of G-8).** Still open.
5. **Packaging.** `csflite` is added to `packages` in `pyproject.toml`, in the same task that creates the folder (T-7). Adding it earlier would break `poetry install`.
6. **Root `templates/` folder.** Left as it is. Django's HTML templates live under `csflite/assessments/templates/assessments/`.
7. **pytest and Django.** `pytest-django`, pinned to an exact version, as a test-only dependency. Tests use a test-only settings file, `csflite/settings_test.py`.
8. **Authentication.** The design's login: one operator password in public mode, a session, no user table. Local mode has no login.
9. **Logout.** A `/logout` route is added: POST only, public mode only. Treated as part of D-8 (decision 21).
10. **Server.** Gunicorn from step 2.
11. **CI.** A CI job builds the image and runs the container smoke check on every pull request, from step 2.
12. **Pages.** Follow the UX prototype's layout (`docs/specs/phase-4/ux/`). No framework, no build step.
13. **Results summary figures.** Coverage %, coverage per CSF group and severity counts live in a new `tools/report_helpers.py`, with `tests/test_report_helpers.py`. CO-3 gets a note: totals over already-scored rows are reporting, not a second scoring implementation.
14. **Import notes.** The import keeps text from the `notes` column. Exports still carry no notes.
15. **Import names.** Display names always come from `csf_lookup.csv`. The import file's name column is ignored.
16. **Example folders.** `input/` and `output/` are deleted with the CLI in step 12.
17. **Extra docs.** Step 13 also updates `README.md` and `docs/CONTRIBUTING.md`. The roadmap's Phase 4 status is left to the architect at release approval.
18. **Scope test paths.** Pointing SC-1 and SC-2 at `tests/web/` changes where the criteria are checked, not the criteria. No decision record is needed.
19. **Branch.** The plan stays on `feat/phase4-web-interface`. The branch carries on after each step's pull request is merged.
20. **CSWP 29 check (INV-27).** An agent builds the CSWP 29 ID list from the official NIST publication, and a test holds `csf_lookup.csv` to it (T-4). The list is a test fixture, not reference data, so `csf_lookup.csv` stays the single reference file (ADR-0004).
21. **Logout.** `/logout` is part of D-8, the public-mode login. No ADR.
22. **Example folders.** Deleting `input/` and `output/` is added to design §15 in T-1. No ADR.
23. **No secret key in any file (CHK-0010 F-15).** The architect decided on 2026-12-23. Test settings read `CSFLITE_SECRET_KEY` from the environment. If it is not set, they generate a random key with Python's `secrets` module when they load. The smoke script and CI do the same for each run. No file holds a key value, so `gitleaks` and Ruff `S105` have nothing to flag.
24. **The mock layer comes from the prototype.**
    - Step 4 ports the three screens of `docs/specs/phase-4/ux/CSFLite Assessment.dc.html` into Django templates. It keeps the prototype's layout.
    - The prototype's stylesheet (`docs/specs/phase-4/ux/_ds/industry-1a6a2978-c340-43c3-a61b-e37dc5114868/styles.css`) is copied to `csflite/assessments/static/assessments/styles.css` without its Google Fonts `@import` line. Pages make no call to an outside service, and use the system fonts instead (CHK-0010 F-6).
    - The prototype's React runtime (`support.js`, `_ds_bundle.js`) is not copied. CO-16 bans a JavaScript framework.
    - The questions come from `csf_lookup.csv` through the loader built at the start of step 4 (CO-7, ADR-0004). The prototype's `CORE` rows are not copied (CHK-0010 F-4). So the screens show the lookup's wording from the start, including ID.AM-01, whose question differs in the prototype.
    - No new sample data is written. The rest of the mock content sits in `csflite/assessments/mock.py`, copied from the prototype. It holds no reference data.
    - The prototype's SOC 2 and HIPAA tracks are left out (NG-1).
    - Where the prototype breaks a contract, the contract wins (design §16). The mock computes no score (CO-3).
    - Every mocked screen shows a "Prototype content" banner.
    - The mock is a build aid, not a deliverable. It is fully removed in step 8.

## Amendments

**Amendment 1 (architect, 2026-12-25, ADR-0014).** A one-time amendment, made by hand. No process rule covers amending an approved plan yet. The architect overrode the "never change a check" rule for this amendment only. It changes two checks and no task's scope. Every task status carries over unchanged.

- T-5's check expects Django 5.2.20, not 5.2.18. The architect raised Django on 2026-12-23 because 5.2.18 has 11 known vulnerabilities.
- T-18's check no longer crashes. A loop variable named `row` replaced the `row()` helper, so the G-15 check crashed on any input. The variable is now `tool_row`.
- ADR-0014 joins the list of files this plan changes outside code.

**Amendment 2 (architect, 2026-12-30, ADR-0015).** A one-time amendment, made by hand. It changes one check and no task's scope. Every task status carries over unchanged.

- T-60's check can now pass. The test helper refused a folder, and T-60 asks it to run `tests/web`. The helper now accepts a folder.
- ADR-0015 joins the list of files this plan changes outside code.

**Amendment 3 (architect, 2027-01-02, ADR-0016).** A one-time amendment, made by hand. It changes one check and removes one test. Every task status carries over unchanged.

- T-84's check can now pass. Its name search matched `governance_checklist` in `tools/assess_helpers.py`, which must not change. It now searches for the whole word `governance_check`.
- `test_published_examples_match_recording` is removed from `tests/test_golden_pipeline.py`. It only checked the example copies in `input/` and `output/`, which T-81 deletes.
- ADR-0016 joins the list of files this plan changes outside code.

**Amendment 4 (architect, 2027-01-02, ADR-0017).** A one-time amendment, made by hand. It changes one check and no task's scope. Every task status carries over unchanged.

- T-85's check can now pass. It refused files that earlier steps had already changed, such as `AGENTS.md` and `schema.md`. It now allows every file on the list below, as T-90 does.
- ADR-0017 joins the list of files this plan changes outside code.

## The mock pieces

`csflite/assessments/mock.py` holds four named pieces. Each feature step deletes one. The task's check proves that piece is gone and the later ones remain.

| Piece | What it holds | Removed by |
|---|---|---|
| `MOCK_SCOPE` | The prototype's sample organization name (`Acme Health Systems`) and one fixed placeholder assessment ID that the Scope screen links to | T-42 |
| `MOCK_FORMS` | The flag that makes Yes / Partial / No and Next inert, so nothing is saved | T-46 |
| `MOCK_RESULTS` | Placeholder (`—`) for every figure on the Results screen | T-54 |
| `MOCK_EXPORTS` | The flag that disables the two export buttons | T-58 |

T-60 then deletes `mock.py` and the banner.

Mock routes use the design's route shapes (§13). While `MOCK_SCOPE` exists, the `<id>` in `/assessments/<id>/...` is not looked up.

The mock has no pytest tests. It is deleted later, and a test cannot change after its hash is taken. Each mock task's check script case is its test. It fails before the work is done.

## Files this plan changes outside code

Only these files in `docs/`, plus the two root files listed, may change. T-90 checks it. A reviewer's review saved as a new `CHK` record in `docs/specs/checks/` is always allowed.

| File | Task |
|---|---|
| `docs/specs/standards.md` | T-1, T-2, T-4, T-10, T-20, T-29, T-39, T-48, T-62, T-76, T-79, T-89 |
| `docs/specs/standards-gaps.md` | T-1, T-2, T-10, T-29, T-39, T-48, T-62, T-76, T-18, T-85 |
| `docs/specs/phase-4/web-interface-scope.md` | T-1 |
| `docs/specs/phase-4/phase-4-web-interface.md` | T-1 |
| `docs/specs/architecture.md` | T-5, T-10, T-15, T-18, T-20, T-62 |
| `docs/specs/schema.md` | T-39 |
| `docs/specs/adr/ADR-0009-tenant-ready-data-model.md` | T-39 |
| `docs/specs/adr/ADR-0013-phase4-build-decisions.md` | T-1 |
| `docs/specs/adr/README.md` | T-1 |
| `docs/specs/adr/ADR-0014-phase4-plan-amendment-1.md` | T-1 (amendment 1) |
| `docs/specs/adr/ADR-0016-phase4-plan-amendment-3.md` | T-1 (amendment 3) |
| `docs/specs/adr/ADR-0017-phase4-plan-amendment-4.md` | T-1 (amendment 4) |
| `docs/development_roadmap.md` | T-18 |
| `docs/specs/csflite-spec-brief.md` | T-85 |
| `docs/GETTING_STARTED.md` | T-86 |
| `docs/CONTRIBUTING.md` | T-87 |
| `README.md` | T-87 |
| `AGENTS.md` | T-79, T-88 |

## Steps and demos

### Step 1 — Housekeeping (T-1 to T-9)

**Demo.** No feature. The test suite passes and `poetry run python manage.py check` is clean.

### Step 2 — Empty scaffold in a hardened container (T-10 to T-19)

**Demo.**
- `docker compose up --build`, then open `http://localhost:8000`. A placeholder page says CSFLite is running.
- `/healthz` returns `ok` on `localhost` and `127.0.0.1`.
- A request with an unknown host name gets a 400.
- Without `CSFLITE_SECRET_KEY`, the container exits with a clear error.
- With `PORT=9000`, the app answers on port 9000.
- `docker compose ps` shows the container healthy. It runs as a non-root user. Poetry is not in the image.
- A pull request runs `gitleaks` over the full history and `osv-scanner` over the dependencies. Both pass.

### Step 3 — Database and authentication (T-20 to T-28)

**Demo.**
- `docker compose run --rm web python manage.py migrate` creates `./var/csflite.db`. Starting the app does not run migrations.
- Local mode: pages open with no login. `/login` and `/logout` return 404.
- Public mode with no password: the container exits with a clear error.
- Public mode with a password: every page redirects to `/login`. A wrong password shows an error. The right one lets you in. A restart keeps you logged in. Logout returns you to `/login`.
- Public mode: plain HTTP redirects to HTTPS, except `/healthz`. With `X-Forwarded-Proto: https`, responses carry HSTS, and cookies are `Secure`.
- Local mode: no redirect, no HSTS.
- The container refuses to start when `CSFLITE_ALLOWED_HOSTS` holds a non-loopback host and public mode is off, and when debug is on in public mode.

### Step 4 — Mock UX from the prototype (T-29 to T-38)

**Demo.**
- `csf_lookup.csv` is loaded once at startup from `CSFLITE_CSF_LOOKUP`. With a broken lookup file, the app behaves as G-18 decides.
- The placeholder page links to the Scope screen. It looks like the prototype's Step 01 screen, with "25 questions · 6 screens".
- Start leads to six section screens: Govern, Identify, Protect, Detect, Respond, Recover. Each shows its questions from `csf_lookup.csv`, with the lookup's wording for ID.AM-01, Yes / Partial / No, the progress bar and the section strip.
- The last section leads to the Results screen layout, with `—` for every figure and disabled export buttons.
- Every screen shows the "Prototype content" banner. Nothing is saved.
- In public mode, every screen still needs the login.

### Step 5 — Assessments (T-39 to T-43)

**Mock piece removed:** `MOCK_SCOPE`.

**Demo.**
- `/` lists assessments. It starts empty.
- The Scope screen asks for an organization name and creates a real assessment.
- The assessment is still listed after a restart. An unknown assessment ID gets a 404.
- Its section screens show the 25 rows of `csf_lookup.csv`.

### Step 6 — Saving answers (T-44 to T-47)

**Mock piece removed:** `MOCK_FORMS`.

**Demo.**
- Answer a section. Next with a blank answer is blocked with an error. The other answers stay.
- Notes are saved. Answers and notes survive a container restart. The list shows progress.

### Step 7 — Results (T-48 to T-56)

**Mock piece removed:** `MOCK_RESULTS`.

**Demo.**
- Finish an assessment. The Results screen shows coverage %, severity counts, coverage per CSF group and the gap heatmap.
- Change a weight in `csf_lookup.csv`, rebuild and restart. The old result does not change. A new assessment uses the new weight.

### Step 8 — Exports and the parity gate (T-57 to T-61)

**Mock piece removed:** `MOCK_EXPORTS`, then the mock module and the banner.

**Demo.**
- Download both CSVs. With the golden answers entered, a `diff` against `tests/fixtures/golden/` shows nothing.
- No code in `csflite/` mentions the mock.

### Step 9 — Evidence files (T-62 to T-70)

New screen part. The prototype has no upload.

**Demo.**
- Attach a PDF to a question. It appears beside the evidence prompt. Download it under its original name.
- On disk it sits at `./var/evidence/<assessment id>/<random name>.pdf`.
- An `.html` file and a file over 25 MB are rejected. The section's answers stay.
- Remove the file. It leaves the list and the disk.
- Results with evidence attached are identical to results without it.
- In public mode, a download without a login redirects to `/login`.

### Step 10 — CSV import (T-71 to T-75)

New screen. The prototype has no import.

**Demo.**
- Import `tests/fixtures/golden/governance_checklist.csv`. You land on the Results screen. The exports match the golden files byte for byte.
- Files with a missing row, a repeated row, `yes` in lowercase, or an unknown ID are each rejected with an error that names the subcategories. The assessment list does not change.

### Step 11 — Error page, CI rule checks and the end-to-end run (T-76 to T-80)

**Demo.**
- A forced error shows a plain error page with no stack trace.
- A pull request shows the new CI checks. The end-to-end run passes in the hardened container.

### Step 12 — Retire the CLI (T-81 to T-84)

**Demo.**
- The CLI, `config/path_config.json`, `input/` and `output/` are gone.
- The full test suite passes, including all three parity tests.
- `git diff <baseline> -- tools/assess_helpers.py` shows nothing.

### Step 13 — Rewrite the docs (T-85 to T-90)

**Demo.**
- `docs/GETTING_STARTED.md` works from a fresh clone, up to the Results screen.
- No current doc tells anyone to run the CLI. ADRs and check records keep their history.

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

Tasks named "Failing tests" write the step's tests first. Their check passes only when every named test file exists and pytest reports failures (exit code 1). A test that cannot even be collected does not count, so each test imports the code under test inside the test function. The tests are then locked.

Log tests use canary values, such as `canary-<random>@test`. They capture logs at DEBUG level with pytest's `caplog` and fail if a canary appears (standards §4). No-session tests send their requests as HTTPS, so the public-mode redirect does not hide the login check.

Three named exceptions do not write a failing test first. The mock tasks (MOCK-1). `tests/ci/check_rules.py` in T-79, a CI guard that is checked by running it. And `tests/container/smoke.py`, a demo script that each step extends; it is not a locked test (CHK-0010 F-7).

Steps that depend on open items start with a "Record decisions" task. It writes the architect's decisions into the records before any test is written against them (CHK-0010 F-12).

Container tasks call `tests/container/smoke.py <step>`. It starts the container with Docker Compose, runs that step's demo with Python's standard library, and stops the container. These checks need Docker on the machine that runs `mark-done.sh`.

| ID | Step | Task | Proven by | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|---|---|
| T-1 | 1 | Record the decisions above. `standards.md`: CO-2 layout, CO-10 web tests and naming, CO-3 note on `tools/report_helpers.py`. `standards-gaps.md`: G-8 partly resolved, naming rules still open. Scope: SC-1 and SC-2 test paths point at `tests/web/`. Design: §13 gains `/logout`, §14 gains the import rules for notes and names, §15 gains `input/` and `output/`. `standards.md`: INV-9's mechanism points at `tests/web/test_web_golden_pipeline.py`. Write `docs/specs/adr/ADR-0013-phase4-build-decisions.md` (CHK-0010 F-8 to F-10): the layout, the web test paths, the change to scope SC-1 and SC-2, `/logout`, `pytest-django`, and `tools/report_helpers.py` as reporting over raw, unformatted values. List it in the ADR index | The check confirms each new text, that ADR-0013 is Accepted and covers each decision, and that no other `docs/` file changed | — | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-1` | 3 | done |
| T-2 | 1 | Name the baseline commit for "`assess_helpers.py` unchanged" in CO-4 and G-9 | The check diffs `tools/assess_helpers.py` against that commit and finds no change | T-1 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-2` | 3 | done |
| T-3 | 1 | Failing tests: a test in `tests/test_csf_lookup_data.py` that every `csf_lookup.csv` ID is in `tests/fixtures/cswp29/subcategory_ids.csv` | The test exists and fails | T-2 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-3` | 3 | done |
| T-4 | 1 | Build `tests/fixtures/cswp29/subcategory_ids.csv` from the official NIST CSWP 29 publication, with the source and retrieval date at the top. An ID not in CSWP 29 stops the task as STUCK. Update the INV-27 mechanism in `standards.md` | The test passes. The fixture names its source | T-3 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-4` | 3 | done |
| T-5 | 1 | Add Django 5.2.20 (raised from 5.2.18, amendment 1) and `pytest-django` at exact versions. Add the `pytest-django` version to `architecture.md` §3. Nothing else | `poetry check --lock` passes. Both versions are exact | T-4 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-5` | 3 | done |
| T-6 | 1 | Failing tests: `tests/web/test_startup.py` loads the Django settings | The test exists and fails | T-5 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-6` | 3 | done |
| T-7 | 1 | Create `manage.py`, `csflite/` (settings, urls, wsgi), the empty `csflite/assessments/` app and `csflite/settings_test.py`. Add `csflite` to `packages`. Settings read `CSFLITE_SECRET_KEY` and `CSFLITE_DEBUG`. Test settings take the key from the environment or generate a random one (decision 23) | `manage.py check` passes. The T-6 test passes. No settings file holds a key value | T-6 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-7` | 5 | done |
| T-8 | 1 | Failing tests: `tests/web/test_env_example.py` compares the `CSFLITE_` variables read in `csflite/` with `.env.example` (CO-20) | The test exists and fails | T-7 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-8` | 3 | done |
| T-9 | 1 | Fill `.env.example` with `CSFLITE_SECRET_KEY` and `CSFLITE_DEBUG` | `tests/web/test_env_example.py` passes | T-8 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-9` | 3 | done |
| T-10 | 2 | Record decisions: G-10 and OI-13. INV-17 adds `/healthz` to its exempt routes. G-10 marked RESOLVED, including what `/healthz` checks. OI-13 marked RESOLVED in `architecture.md` | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-9 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-10` | 3 | done |
| T-11 | 2 | Failing tests: `tests/web/test_config.py` (no secret key fails startup, debug off by default, only loopback hosts, a canary secret key never appears in captured logs); `tests/web/test_health.py` (`/` answers 200, `/healthz` returns `ok`, other hosts get 400); `tests/web/test_compose.py` (compose publishes on `127.0.0.1`, passes `PORT`) | The tests exist and fail | T-10 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-11` | 3 | done |
| T-12 | 2 | Settings: secret key required, debug off by default, only loopback hosts allowed, logs to stdout | `tests/web/test_config.py` passes | T-11 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-12` | 5 | done |
| T-13 | 2 | Placeholder home page that reads `CSFLite is running`, `/healthz`, base template | `tests/web/test_health.py` passes. `/` shows `CSFLite is running` | T-12 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-13` | 5 | done |
| T-14 | 2 | Add Gunicorn 26.2.0 at an exact version | `poetry check --lock` passes. The version is exact | T-13 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-14` | 3 | done |
| T-15 | 2 | Hardened Dockerfile on `python:3.12.15-slim`: two stages, Poetry pinned and only in the build stage, non-root user, Gunicorn with one worker on `0.0.0.0:$PORT`, unbuffered output, `HEALTHCHECK` runs `csflite/healthcheck.py`, which calls `/healthz` with a host name taken from `CSFLITE_ALLOWED_HOSTS` (G-10). Mark the `architecture.md` §3 container row CONFIRMED once the image builds. `.dockerignore` keeps `var/`, `.env`, `.venv` and `.git` out | The image builds. The Dockerfile has two stages, a non-root `USER`, a pinned Poetry and the health check. The health check sends an allowed host. The container row is CONFIRMED (INV-26, CO-12) | T-14 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-15` | 5 | done |
| T-16 | 2 | `docker-compose.yml`: one service, `127.0.0.1:${PORT:-8000}:${PORT:-8000}`, `PORT` passed in, secret key from `.env` | `tests/web/test_compose.py` passes | T-15 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-16` | 3 | done |
| T-17 | 2 | `tests/container/smoke.py` with the step 2 demo, including the user, that Poetry is absent and the health status. It generates a random secret key for each run (decision 23). Add a CI job that builds the image and runs it on every pull request | `smoke.py 2` exits 0. `smoke.py` holds no key value. The CI job exists | T-16 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-17` | 5 | done |
| T-18 | 2 | CI scans: `osv-scanner` for dependencies (INV-28), `gitleaks` over the full history (INV-18). Each scanner at an exact version, never `latest` (CO-12, CHK-0010 F-3). Poetry pinned in CI. Add both tools and their versions to `architecture.md` §3, and update its CI row. Mark G-15 resolved. Close TD-3 in `docs/development_roadmap.md` | Both jobs exist. Each scanner and Poetry has an exact version in CI. `architecture.md` §3 lists both scanners with the same versions. G-15 is RESOLVED. TD-3 is closed | T-17 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-18` | 5 | done |
| T-19 | 2 | Add `PORT` to `.env.example` | `tests/web/test_env_example.py` passes | T-18 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-19` | 3 | done |
| T-20 | 3 | Record decisions: OI-3, OI-4, OI-5 and F-12. The rules go into `standards.md`. The three `architecture.md` items are marked RESOLVED | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-19 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-20` | 3 | done |
| T-21 | 3 | Failing tests: `tests/web/test_guards.py` (the three startup guards); `tests/web/test_database.py` (fixed path, SQLite foreign keys on, no migrations at startup, database sessions); `tests/web/test_login.py` (local mode has no login and 404s `/login`; public mode redirect, wrong password, right password, CSRF, `/healthz` needs no session (G-10), a canary password never appears in captured logs, right or wrong); `tests/web/test_logout.py`; `tests/web/test_compose_data.py` (volume mapping, new variables passed); `tests/web/test_https.py` (HTTPS settings in both modes, redirect with the `/healthz` exemption, HSTS value, `Secure` cookies). Public-mode login and logout tests send their requests as HTTPS, so they hold once the redirect exists | The tests exist and fail | T-20 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-21` | 3 | done |
| T-22 | 3 | Settings: `CSFLITE_PUBLIC`, `CSFLITE_PASSWORD`, `CSFLITE_ALLOWED_HOSTS` and the guards (INV-14 b and c, INV-20). SQLite at `/data/csflite.db`. Database-backed sessions. CSRF on | `test_guards.py` and `test_database.py` pass | T-21 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-22` | 5 | done |
| T-23 | 3 | `/login`, the password check, and middleware that sends every page to `/login` in public mode | `test_login.py` passes | T-22 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-23` | 5 | done |
| T-24 | 3 | `/logout`: POST only, CSRF-protected, ends the session, redirects to `/login`, public mode only | `test_logout.py` passes | T-23 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-24` | 3 | done |
| T-25 | 3 | HTTPS rules in public mode only: redirect except `/healthz`, `Secure` cookies, HSTS one year without `includeSubDomains` or `preload`, trust `X-Forwarded-Proto` | `test_https.py` passes (INV-30, SC-6) | T-24 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-25` | 5 | done |
| T-26 | 3 | Compose: mount `./var` at `/data`, pass the new variables. Migrations stay a separate command | `test_compose_data.py` passes | T-25 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-26` | 3 | done |
| T-27 | 3 | Extend `smoke.py` with the step 3 demo, including login with a saved cookie, a restart, logout, the HTTPS redirect, HSTS and `Secure` cookies with `X-Forwarded-Proto: https` | `smoke.py 3` exits 0 | T-26 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-27` | 5 | done |
| T-28 | 3 | Add the three new variables to `.env.example` | `tests/web/test_env_example.py` passes | T-27 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-28` | 3 | done |
| T-29 | 4 | Record decisions: G-18 (F-9), and CHK-0007 #4 (whether `CSFLITE_CSF_LOOKUP` and `CSFLITE_MEDIA_ROOT` stay variables) as a resolved gap in `standards-gaps.md` | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-28 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-29` | 3 | done |
| T-30 | 4 | Failing tests: `tests/web/test_lookup.py` (loaded once from `CSFLITE_CSF_LOOKUP`, never stored in a model, bad file per G-18) | The test exists and fails | T-29 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-30` | 3 | done |
| T-31 | 4 | Load `csf_lookup.csv` once at startup from `CSFLITE_CSF_LOOKUP` | `test_lookup.py` passes (CO-7) | T-30 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-31` | 5 | done |
| T-32 | 4 | Add `CSFLITE_CSF_LOOKUP` to `.env.example` | `tests/web/test_env_example.py` passes | T-31 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-32` | 3 | done |
| T-33 | 4 | Add WhiteNoise 6.12.0 at an exact version. Copy the prototype stylesheet to `csflite/assessments/static/assessments/styles.css`, with its Google Fonts `@import` line removed (CHK-0010 F-6) | The version is exact. The file matches the prototype's except that one line. Nothing in `csflite/` loads Google Fonts. Django's static finder finds it | T-32 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-33` | 3 | done |
| T-34 | 4 | Create `csflite/assessments/mock.py` with the four pieces. It holds no reference data: no subcategory ID, name, question, evidence prompt or weight | All four names exist. `MOCK_QUESTIONS` does not. No subcategory ID appears in the file | T-33 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-34` | 3 | done |
| T-35 | 4 | Port the prototype's header and Scope screen to `/assessments/new`, with the banner. Sections and counts come from the lookup, the sample organization from `MOCK_SCOPE`. The placeholder page links to it | The page shows "Step 01 — Scope", "25 questions · 6 screens", the six section names and the banner. No page loads `support.js`, `_ds_bundle.js` or React | T-34 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-35` | 5 | done |
| T-36 | 4 | Port the Questionnaire screens to `/assessments/<id>/section/1` to `6`: questions from the lookup, Yes / Partial / No, progress bar, section strip, Back and Next, all inert while `MOCK_FORMS` is set | Each of the six pages shows its lookup rows, the lookup's ID.AM-01 question, the banner and no POST form. Section 7 is a 404 | T-35 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-36` | 5 | done |
| T-37 | 4 | Port the Results screen layout to `/assessments/<id>/results`: `—` for every figure, the heatmap table, both export buttons disabled | The page shows the headings, `—` placeholders, the banner and disabled export buttons | T-36 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-37` | 5 | done |
| T-38 | 4 | Extend `smoke.py` with the step 4 demo, in local and public mode | `smoke.py 4` exits 0 | T-37 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-38` | 5 | done |
| T-39 | 5 | Record decisions: G-22, G-12 and G-1. Resolving G-1 amends `schema.md` and ADR-0009 to match | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-38 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-39` | 3 | done |
| T-40 | 5 | Failing tests: `tests/web/test_assessment_model.py` (UUID key, UTC times, no tenancy fields, lifecycle per G-12); `tests/web/test_assessment_pages.py` (empty list, Scope creates an assessment and opens section 1, blank name rejected, unknown ID 404 on section and results, CSRF, each section shows its lookup rows, ID.AM-01 shows the lookup's question, Scope counts come from the lookup, `/`, `/assessments/new`, section and results pages each refuses a request with no session in public mode (INV-17), a canary organization name never appears in captured logs) | The tests exist and fail | T-39 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-40` | 3 | done |
| T-41 | 5 | Assessment model and migration | `test_assessment_model.py` passes. No missing migrations | T-40 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-41` | 5 | done |
| T-42 | 5 | Assessment list at `/`, replacing the placeholder. The Scope screen creates an assessment. IDs are looked up. Delete `MOCK_SCOPE` | `test_assessment_pages.py` passes. `MOCK_SCOPE` is gone; the other three pieces remain | T-41 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-42` | 5 | done |
| T-43 | 5 | Extend `smoke.py` with the step 5 demo, including a restart | `smoke.py 5` exits 0 | T-42 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-43` | 5 | done |
| T-44 | 6 | Failing tests: `tests/web/test_response_model.py` (UUID key, one response per subcategory per assessment, unknown subcategory rejected, cascade delete, no tenancy fields); `tests/web/test_answers.py` (exact responses only, blanks block Next and keep the other answers, nothing defaulted, notes saved, progress shown, CSRF, the section POST refuses a request with no session in public mode (INV-17), canary notes and the submitted response values never appear in captured logs) | The tests exist and fail | T-43 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-44` | 3 | done |
| T-45 | 6 | Response model and migration | `test_response_model.py` passes. No missing migrations | T-44 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-45` | 5 | done |
| T-46 | 6 | Section screens save answers and notes. Delete `MOCK_FORMS` | `test_answers.py` passes (INV-1, INV-4, F-6). `MOCK_FORMS` is gone; the other two pieces remain | T-45 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-46` | 5 | done |
| T-47 | 6 | Extend `smoke.py` with the step 6 demo, including a restart | `smoke.py 6` exits 0 | T-46 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-47` | 5 | done |
| T-48 | 7 | Record decisions: G-3 and G-19 (F-11) | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-47 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-48` | 3 | done |
| T-49 | 7 | Failing tests: `tests/web/test_digest.py`; `tests/web/test_result_model.py` (cannot be updated, per G-3; deleting an Assessment deletes its Results, INV-22); `tests/web/test_scoring_call.py` (row order, names from the lookup, `assess_helpers` called unchanged, fewer than 25 answers per G-19); `tests/test_report_helpers.py`; `tests/web/test_results_page.py` (the page refuses a request with no session in public mode (INV-17)); `tests/web/test_reweighting.py` | The tests exist and fail | T-48 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-49` | 3 | done |
| T-50 | 7 | Compute `lookup_digest`, the SHA-256 of `csf_lookup.csv`, at startup | `test_digest.py` passes | T-49 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-50` | 3 | done |
| T-51 | 7 | Result model and migration: both outputs and `lookup_digest`, no updates after save | `test_result_model.py` passes (INV-8, INV-21). No missing migrations | T-50 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-51` | 5 | done |
| T-52 | 7 | Scoring call: rows from saved answers, sorted by subcategory ID descending, names from the lookup, `assess_helpers` called unchanged, Result saved | `test_scoring_call.py` passes (CO-3, CO-6) | T-51 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-52` | 5 | done |
| T-53 | 7 | `tools/report_helpers.py`: coverage % (earned weight ÷ total weight), coverage per CSF group, severity counts. Pure functions | `tests/test_report_helpers.py` passes (CO-10) | T-52 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-53` | 5 | done |
| T-54 | 7 | Results screen shows the saved Result, never re-scored. Start over link. Delete `MOCK_RESULTS` | `test_results_page.py` passes. `MOCK_RESULTS` is gone; `MOCK_EXPORTS` remains | T-53 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-54` | 5 | done |
| T-55 | 7 | Reweighting: a past Result does not change when the lookup changes | `test_reweighting.py` passes (SC-4) | T-54 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-55` | 5 | done |
| T-56 | 7 | Extend `smoke.py` with the step 7 demo | `smoke.py 7` exits 0 | T-55 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-56` | 5 | done |
| T-57 | 8 | Failing tests: `tests/web/test_exports.py` (file names, columns, no notes or evidence columns, both export routes each refuses a request with no session in public mode (INV-17)); `tests/web/test_web_golden_pipeline.py` (golden answers entered through the web form give byte-identical exports) | The tests exist and fail | T-56 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-57` | 3 | done |
| T-58 | 8 | CSV export route: the saved Result through `write_to_csv()` to a temporary file, streamed back with the exact file names. Delete `MOCK_EXPORTS` | `test_exports.py` passes (CO-9, CO-13). `MOCK_EXPORTS` is gone | T-57 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-58` | 5 | done |
| T-59 | 8 | Parity gate | `tests/web/test_web_golden_pipeline.py` passes (SC-2, INV-9) | T-58 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-59` | 5 | done |
| T-60 | 8 | Delete `mock.py` and the banner | No file in `csflite/` names `mock` or `Prototype content`. The web tests pass | T-59 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-60` | 3 | done |
| T-61 | 8 | Extend `smoke.py` with the step 8 demo: golden answers in the container, both files downloaded and diffed against the fixtures | `smoke.py 8` exits 0 | T-60 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-61` | 5 | done |
| T-62 | 9 | Record decisions: G-2, G-11 and OI-6 | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-61 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-62` | 3 | done |
| T-63 | 9 | Failing tests: `tests/web/test_evidence_storage.py`; `tests/web/test_evidence_upload.py` (upload refuses a request with no session in public mode (INV-17), a canary original filename never appears in captured logs); `tests/web/test_evidence_download.py` (download refuses a request with no session in public mode (INV-17)); `tests/web/test_evidence_remove.py` (remove refuses a request with no session in public mode (INV-17)); `tests/web/test_evidence_parity.py` | The tests exist and fail | T-62 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-63` | 3 | done |
| T-64 | 9 | Evidence model and migration. Storage under `CSFLITE_MEDIA_ROOT` as `<assessment id>/<random name>.<ext>`, per G-2. Original name in the database only | `test_evidence_storage.py` passes (INV-12, INV-21). No missing migrations | T-63 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-64` | 5 | done |
| T-65 | 9 | Upload beside the evidence prompt: 9 extensions, at most 25 MB, errors keep the answers | `test_evidence_upload.py` passes (INV-3, F-8) | T-64 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-65` | 5 | done |
| T-66 | 9 | Download: streamed attachment, safely encoded file name, evidence must belong to the assessment in the URL, login applies, no public media URL | `test_evidence_download.py` passes (INV-11) | T-65 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-66` | 5 | done |
| T-67 | 9 | Remove: POST only, deletes row and file. Deleting a response deletes its files | `test_evidence_remove.py` passes (INV-13, INV-22) | T-66 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-67` | 5 | done |
| T-68 | 9 | Parity with evidence attached to several questions | `test_evidence_parity.py` passes (SC-5, INV-6) | T-67 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-68` | 5 | done |
| T-69 | 9 | Extend `smoke.py` with the step 9 demo | `smoke.py 9` exits 0 | T-68 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-69` | 5 | done |
| T-70 | 9 | Add `CSFLITE_MEDIA_ROOT` to `.env.example` | `tests/web/test_env_example.py` passes | T-69 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-70` | 3 | done |
| T-71 | 10 | Failing tests: `tests/web/test_import_form.py` (readable CSV, required columns, all 25 exactly once, exact responses, errors name the subcategories, the import page refuses a request with no session in public mode (INV-17)); `tests/web/test_import_save.py` (unknown ID rejected by the scoring guard, nothing left after any failure, notes imported, names from the lookup, a canary organization name and canary notes never appear in captured logs); `tests/web/test_web_import.py` (import parity) | The tests exist and fail | T-70 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-71` | 3 | done |
| T-72 | 10 | Import page at `/assessments/import`: organization name and file, with the form checks | `test_import_form.py` passes (INV-1, INV-2, F-7) | T-71 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-72` | 5 | done |
| T-73 | 10 | Score and save in one transaction: assessment, answers with notes, Result | `test_import_save.py` passes | T-72 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-73` | 5 | done |
| T-74 | 10 | Import parity: the golden checklist imported gives byte-identical exports | `tests/web/test_web_import.py` passes (SC-2) | T-73 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-74` | 5 | done |
| T-75 | 10 | Extend `smoke.py` with the step 10 demo | `smoke.py 10` exits 0 | T-74 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-75` | 5 | done |
| T-76 | 11 | Record decisions: G-17 (F-4) | Each named item is recorded and marked RESOLVED. No other `docs/` file changed | T-75 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-76` | 3 | done |
| T-77 | 11 | Failing tests: `tests/web/test_errors.py` (error page without a trace) | The test exists and fails | T-76 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-77` | 3 | done |
| T-78 | 11 | Plain error page with no details, per G-17 | `test_errors.py` passes (F-4) | T-77 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-78` | 3 | done |
| T-79 | 11 | Code-rule checks in CI, in `tests/ci/check_rules.py` plus Ruff: Ruff bans `boto3` (CO-17) and CLI imports from `tools/` (CO-19); no missing migrations (CO-14); no `package.json` (CO-16); no task-queue packages (CO-18); `CSFLITE_` prefix (CO-8); no compliance claims in exports or reports (INV-29). Record the new Ruff rules in CO-11 and in the `AGENTS.md` Commands section | `check_rules.py all` and Ruff pass. CI runs both. CO-11 and `AGENTS.md` name the new Ruff rules | T-78 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-79` | 5 | done |
| T-80 | 11 | End-to-end run in a fresh hardened container: every section, evidence, results, exports diffed against golden, then public mode with login and logout | `smoke.py e2e` exits 0 (SC-1, SC-3) | T-79 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-80` | 5 | done |
| T-81 | 12 | Delete `tools/governance_check.py`, `tests/test_governance_check.py`, `config/path_config.json`, `input/` and `output/` | The three parity tests pass first. The files are gone | T-59, T-68, T-74, T-80 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-81` | 3 | done |
| T-82 | 12 | Delete `get_paths()`, its `__all__` entry and its two tests | The full test suite passes | T-81 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-82` | 3 | done |
| T-83 | 12 | Remove the Ruff ban on CLI imports (CO-19) | Ruff passes. The ban is gone | T-82 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-83` | 3 | done |
| T-84 | 12 | Sweep: no code, test or config file names the CLI, `path_config` or `get_paths()`. `assess_helpers.py` matches the baseline | A name search and the baseline diff (CO-4) | T-83 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-84` | 3 | done |
| T-85 | 13 | Spec brief: rewrite §2, the §3 path configuration section, §4, §5 with its boundary rules, §6 and §7 for the web app. Closes G-5 | The check confirms the sections no longer describe the CLI | T-84 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-85` | 3 | todo |
| T-86 | 13 | Rewrite `docs/GETTING_STARTED.md`: `.env`, `docker compose up`, migrate, first assessment, public mode behind a TLS proxy | The check confirms the sections and that the guide uses the same commands as `smoke.py` | T-85 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-86` | 3 | todo |
| T-87 | 13 | Update `README.md` and `docs/CONTRIBUTING.md` for the web app | The check confirms neither tells anyone to run the CLI | T-86 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-87` | 3 | todo |
| T-88 | 13 | Rewrite the Architecture section of `AGENTS.md` for the web app and the CO-2 layout | The check confirms the CLI section is gone and the layout is described | T-87 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-88` | 3 | todo |
| T-89 | 13 | `standards.md`: rows built in this plan move from `unbuilt` to `installed`. CO-19 retired. CO-10 rewritten. The §7 counts updated | The check compares row statuses with this plan. §7 changed | T-88 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-89` | 3 | todo |
| T-90 | 13 | Confirm that only the files listed in "Files this plan changes outside code" changed | The check compares changed files with the list | T-89 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-90` | 3 | todo |

## How the tasks cover the scope

| Success criterion | Tasks |
|---|---|
| SC-1 An assessment completes end to end in the browser | T-80 |
| SC-2 Web output is byte-identical to the golden fixtures | T-59, T-74 |
| SC-3 The container starts from `docker compose up` with no host Python | T-17, T-80 |
| SC-4 A past result does not change when the lookup is reweighted | T-55 |
| SC-5 Evidence is reachable only through the app and never changes a score | T-66, T-68 |
| SC-6 Public mode refuses to start without a password, and redirects HTTP to HTTPS | T-22, T-25 |

| Deliverable | Tasks |
|---|---|
| D-1 Web questionnaire | T-30 to T-47 |
| D-2 Evidence upload | T-63 to T-70 |
| D-3 Report and heatmap | T-49 to T-61 |
| D-4 Persistence | T-22, T-41, T-45, T-51, T-64 |
| D-5 CSV import | T-71 to T-75 |
| D-6 Container and local profile | T-11 to T-19 |
| D-7 Network runs | T-22, T-25, T-86 |
| D-8 Public mode | T-21 to T-28 |
| D-9 Retire the CLI | T-81, T-84 |
| D-10 Retire path config | T-81, T-82 |
| D-11 Rewrite spec brief sections | T-85 |

## Rules from the standards record

CSFLite has no ruleset. These are the `docs/specs/standards.md` rows the scope covers (scope §2), and where each is built or checked.

| Rule | Tasks | How it is checked |
|---|---|---|
| CO-1 Organization data under `./var` at `/data` | T-26 | Compose test, smoke script |
| CO-2 Django layout | T-1, T-7 | `manage.py check`, layout recorded |
| CO-3 Scoring only in `assess_helpers.py` | T-1, T-37, T-52, T-53 | Mock computes no figure. Scoring tests, parity tests |
| CO-4 `assess_helpers.py` unchanged | T-2, T-84 | Baseline diff. Also the gate |
| CO-5 Intake checks in form and import; unknown ID in scoring | T-46, T-72, T-73 | Answer and import tests |
| CO-6 Sort rows, names from the lookup | T-52, T-59 | Web parity test |
| CO-7 Lookup loaded once, never in the database | T-31 | Lookup tests |
| CO-8 `CSFLITE_` prefix | T-79 | CI check |
| CO-9 Export file names | T-58 | Export tests |
| CO-10 Tests mirror `tools/`; web tests in `tests/web/` | T-1, T-53, T-89 | `tests/test_report_helpers.py` exists |
| CO-11 Black, Ruff, Bandit | Every task, T-79 | The gate. T-79 records the new Ruff rules |
| CO-12 Exact pins | T-5, T-14, T-15, T-18, T-33 | Lock checks. T-18 checks the scanner and CI Poetry versions |
| CO-13 Exports written by `write_to_csv()` | T-58 | Export tests, parity tests |
| CO-14 Every schema change is a migration | T-41, T-45, T-51, T-64, T-79 | No missing migrations |
| CO-15 Checklist template frozen | — | Existing test, in the gate |
| CO-16 No JavaScript framework or build step | T-35, T-79 | Mock pages load no prototype script. CI check |
| CO-17 No cloud SDK | T-79 | Ruff ban |
| CO-18 No task queues | T-79 | Lock file check |
| CO-19 No CLI imports from `tools/` | T-79, T-83 | Ruff ban, removed after the CLI |
| CO-20 Variables listed in `.env.example` | T-8, T-9, T-19, T-28, T-32, T-70 | `tests/web/test_env_example.py` |
| INV-1 Exact responses, no blanks, no defaults | T-46, T-72 | Answer and import tests |
| INV-2 Import: all 25 once, nothing left on failure | T-72, T-73 | Import tests |
| INV-3 Evidence extensions and size | T-65 | Upload tests |
| INV-4 Subcategory IDs checked against the lookup | T-45, T-46 | Model and answer tests |
| INV-5 Scoring rules | — | Existing tests, in the gate |
| INV-6 Evidence never affects scoring | T-68 | Parity with evidence |
| INV-7 A Result needs all 25 answers | T-52 | Scoring tests. Missing rows: G-19 |
| INV-8 Results never change | T-51, T-55 | Result and reweighting tests |
| INV-9 Byte-identical exports | T-1, T-59, T-68, T-74 | Parity tests |
| INV-10 Lookup file passes its tests | T-31 | Existing test, in the gate |
| INV-27 IDs checked against CSWP 29 | T-3, T-4 | Test against a CSWP 29 ID list built from the NIST publication |
| INV-11 Evidence download only through the app | T-66 | Download tests |
| INV-12 Random storage names | T-64 | Storage tests |
| INV-13 Remove is a POST and deletes the file | T-67 | Remove tests |
| INV-14 Startup guards | T-12, T-22 | Config and guard tests, smoke script |
| INV-15 `127.0.0.1` only, loopback hosts, 400 for others | T-11, T-16, T-17 | Compose test, smoke script |
| INV-17 Login on every page in public mode | T-21, T-23, T-38, T-40, T-44, T-49, T-57, T-63, T-71 | A no-session test for each design §13 route, in the step that builds it. Mock screens checked in public mode by the smoke script |
| INV-18 Secrets only from the environment, none in history | T-18 | `gitleaks` |
| INV-19 CSRF on every POST | T-22, T-24, T-42, T-46 | Settings, logout, page and answer tests |
| INV-20 No debug in public mode | T-22 | Guard tests |
| INV-30 HTTPS in public mode | T-25 | HTTPS tests |
| INV-21 UUID keys, UTC times | T-41, T-51, T-64 | Model tests |
| INV-22 Cascading deletes and file removal | T-44, T-49, T-67 | Assessment to Response, Assessment to Result, Response to Evidence and file |
| INV-23 SQLite foreign keys on | T-22 | Database test |
| INV-24 CI required before merge | — | A GitHub setting. A person checks it (G-16) |
| INV-25 Migrations never at startup | T-22 | Database test |
| INV-26 Hardened container | T-15, T-17 | Dockerfile check, smoke script |
| INV-28 No critical vulnerable dependency | T-18 | `osv-scanner` |
| INV-29 No compliance claims | T-79 | CI check |
| §4 No secret values in logs | T-11, T-21 | Canary secret key and password, checked in captured logs |
| §4 No response values, notes, labels, organization names or original filenames in logs | T-40, T-44, T-63, T-71 | Canary values in each flow, checked in captured logs |

## Not in this plan

- **SOC 2 and HIPAA tracks.** Phase 5 (NG-1). The prototype's track buttons are not ported.
- **User accounts, roles, tenancy.** Out of Phase 4 (NG-2, G-1). No tenancy fields in the models.
- **Hosted profiles, object storage, Postgres.** Phase 7 (NG-3, ADR-0011).
- **A template for network runs.** CSFLite ships none (ADR-0011).
- **Encryption at rest and malware scanning of evidence.** The operator's responsibility (design §18, OI-7).
- **INV-16.** Deferred to Phase 7 (ADR-0011).
- **The prototype's JavaScript.** Its React runtime, its in-browser scoring and its CSV generation (design §16, CO-16).
- **The roadmap's Phase 4 status.** The architect updates it at release approval.
- **Renaming the root `templates/` folder.**

## Open items for the architect

Settle each before the step it blocks. The step's "Record decisions" task writes the answer into the records. Each row names the tasks it affects.

| ID | Item | My recommendation | Before step | Affects |
|---|---|---|---|---|
| G-9 | Baseline commit for "`assess_helpers.py` unchanged" | `20299b4`, the last commit that changed the file | 1 | T-2 |
| NET-1 | T-4 needs the NIST CSWP 29 publication. This cloud session cannot reach `nist.gov`. The network allows only package and code hosts | Run T-4 where `nist.gov` is reachable, or add the host to this environment | 1 | T-4 |
| G-8 (rest) | Python naming rules beyond Black and Ruff | Leave open | 1 | T-1 |
| PIN-1 | `pytest-django` has no version in `architecture.md` §3 | The latest release on the day of T-5, recorded in §3 in the same task | 1 | T-5 |
| G-10 | Does `/healthz` skip the login? What does it check? On a network run, a health check to `localhost` fails the host check | Decided 2026-12-23: `/healthz` skips the login, so INV-17 is amended. The health check sends a host name from `CSFLITE_ALLOWED_HOSTS`, so INV-15 is unchanged. Still open: whether `/healthz` touches the database. Recommendation: no, it returns `ok` | 2 | T-10, T-11, T-15, T-23 |
| OI-3 | How the password is compared | Decide before step 3 | 3 | T-23 |
| OI-4 | Cookie flags beyond `Secure`, and session lifetime | Decide before step 3 | 3 | T-22, T-25 |
| OI-5 | Login rate limit | Decide before step 3 | 3 | T-23 |
| F-12 | What happens on a wrong password | Decide before step 3 | 3 | T-23 |
| MOCK-1 | The mock has no pytest tests, because a test cannot change after its hash is taken and the mock is deleted. Its checks live in the check script | Accept | 4 | T-33 to T-38 |
| G-1 | Tenancy columns. `schema.md` and ADR-0009 still describe tenant-ready tables. Scope NG-2 and design §3 say no tenancy in Phase 4 (CHK-0010 F-11) | Amend `schema.md` and ADR-0009 to drop the tenant columns for Phase 4 | 5 | T-39, T-40, T-41, T-44, T-45 |
| G-22 | Files per response, upload memory settings, import file size, list pagination | Decide before step 5 | 5 | T-42, T-65, T-72 |
| G-12 | When an assessment's status changes, whether a finished one can be edited, when a Result is created | Decide before step 5 | 5 | T-41, T-52, T-73 |
| CHK-0007 #4 | Whether `CSFLITE_CSF_LOOKUP` and `CSFLITE_MEDIA_ROOT` stay variables or become fixed paths, as the database path did (CHK-0010 F-11) | Keep both as variables, with the design's paths as defaults | 4 | T-29, T-31, T-32, T-64, T-70 |
| G-18 | What happens if `csf_lookup.csv` is bad at startup | Refuse to start | 4 | T-31 |
| G-3 | One Result per assessment, or many | Follow the schema: many, the latest counts | 7 | T-51 |
| G-19 | Results requested with fewer than 25 answers | Refuse, and name the missing subcategories | 7 | T-52 |
| G-2 | Evidence storage path | Follow the design: `<assessment id>/<random name>.<ext>` | 9 | T-64 |
| G-11 | Transactions for import and evidence removal | Import in one transaction. Delete the row, then the file | 9 | T-67, T-73 |
| OI-6 | Upload checks beyond the extension | Decide before step 9 | 9 | T-65 |
| G-17 | Error page, and behaviour when the database is unreachable | A plain 500 page with no details | 11 | T-78 |
| OI-13 | CI actions pinned by tag, not commit | Decide before step 2 | 2 | T-18 |
| SC-1 tool | End-to-end run with Django's test client or a real browser | Python's standard library against the container. There is no JavaScript to test | 11 | T-80 |
| G-16 | Making CI a required check is a GitHub setting | A person checks it | — | INV-24 |
