---
plan: phase4-web-interface
scope_doc: docs/specs/phase-4/web-interface-scope.md
status: draft
round_limit: 5
---

# Plan phase4-web-interface — Phase 4 Web Interface

> Draft. Not approved. Do not start IMPLEMENT until the architect approves and runs `harness/loop/approve.sh phase4-web-interface`.
> The check script (`phase4-web-interface.check.sh`) and the gate (`phase4-web-interface.gate.yaml`) are not written yet. They are written once the open items below are settled, because the checks depend on the answers.

## What this plan delivers

Replace the CSFLite CLI with a web application that ships as one container image the operator runs themselves (scope §1).

## The approach in plain words

- **Infrastructure first.** Step 1 is housekeeping. Step 2 puts a bare Django app in a container. Every later step adds to that same running app.
- **Authentication first.** Step 3 adds the database and the public-mode login before any assessment feature.
- **A demo per step.** Every step ends with something that can be shown working, in the browser or with a command. Each demo is also proven by an automated test. The demos live in this plan only. The scope does not change.
- **Simple first, hardened later.** The step 2 container is simple. Step 8 hardens it.
- **HTTPS rules arrive in step 8.** Step 3 builds the login without the public-mode HTTPS rules (INV-30). Step 8 adds them. Until step 8, public mode on the branch works over plain HTTP. Nothing is released in between, so the gap exists only on the branch and on `master` between merges. After step 8, logging in to public mode in a browser needs a TLS proxy. Local mode is unaffected.
- **One plan, one branch, a pull request per step.** All work is on `feat/phase4-web-interface`. When a step's demo passes, that step is merged to `master` and the branch carries on. `master` always works: each step leaves a running app, and the CLI stays until step 9.
- **The CLI goes last.** Step 9 deletes it only after all three parity tests pass (T-37, T-45, T-51).

## Decisions taken (architect, 2026-12-05)

1. **Layout (G-8, CO-2).** Django code lives in `csflite/`. `csflite/` is the project package: settings, URLs, WSGI. Apps sit inside it, starting with `csflite/assessments/`, which holds its models, views, forms and templates. `manage.py` sits at the repo root.
2. **Web tests (G-8, CO-10).** Web tests live in `tests/web/`. A web test whose file name would repeat an existing test file is named `test_web_<stub>.py`.
3. **Web parity test.** It lives in `tests/web/`, not in `tests/test_golden_pipeline.py`. Scope SC-2 is updated to say so. `tests/test_golden_pipeline.py` stays: it tests the scoring code directly.
4. **Python naming rules beyond Black and Ruff (rest of G-8).** Still open.
5. **Packaging.** `csflite` is added to `packages` in `pyproject.toml`, in the same task that creates the folder (T-5). Adding it earlier would break `poetry install`.
6. **Root `templates/` folder.** Left as it is. Django's HTML templates live under `csflite/assessments/templates/assessments/`.
7. **pytest and Django.** `pytest-django`, pinned to an exact version, as a test-only dependency. Tests use a test-only settings file with a dummy secret key.
8. **Authentication.** The design's login: one operator password in public mode, a session, no user table. Local mode has no login.
9. **Logout.** A `/logout` route is added: POST only, public mode only. Treated as part of D-8 (see open item P-2).
10. **Server.** Gunicorn from step 2.
11. **CI.** A CI job builds the image and runs the container smoke check on every pull request, from step 2.
12. **Pages.** Follow the UX prototype's layout (`docs/specs/design/ux/`) with simple hand-written CSS. No framework, no build step.
13. **Results summary figures.** Coverage %, coverage per CSF group and severity counts live in a new `tools/report_helpers.py`, with `tests/test_report_helpers.py`. CO-3 gets a note: totals over already-scored rows are reporting, not a second scoring implementation.
14. **Import notes.** The import keeps text from the `notes` column. Exports still carry no notes.
15. **Import names.** Display names always come from `csf_lookup.csv`. The import file's name column is ignored.
16. **Example folders.** `input/` and `output/` are deleted with the CLI in step 9.
17. **Extra docs.** Step 10 also updates `README.md` and `docs/CONTRIBUTING.md`. The roadmap's Phase 4 status is left to the architect at release approval.

## Files this plan changes outside code

Only these files in `docs/`, plus the two root files listed, may change. T-69 checks it.

| File | Task |
|---|---|
| `docs/specs/standards.md` | T-1, T-2, T-68 |
| `docs/specs/standards-gaps.md` | T-1, T-2 |
| `docs/specs/phase-4/web-interface-scope.md` | T-1 |
| `docs/specs/design/phase-4-web-interface.md` | T-1 |
| `docs/specs/csflite-spec-brief.md` | T-64 |
| `docs/GETTING_STARTED.md` | T-65 |
| `docs/CONTRIBUTING.md` | T-66 |
| `README.md` | T-66 |
| `AGENTS.md` | T-67 |

## Steps and demos

### Step 1 — Housekeeping (T-1 to T-6)

**Demo.** No feature. The test suite passes and `poetry run python manage.py check` is clean.
**Merge point.** After T-6.

### Step 2 — Django scaffold in a simple container (T-7 to T-14)

**Demo.**
- `docker compose up --build`, then open `http://localhost:8000`. A placeholder page says CSFLite is running.
- `curl localhost:8000/healthz` returns `ok`. The same works on `127.0.0.1`.
- A request with an unknown host name gets a 400.
- Without `CSFLITE_SECRET_KEY`, the container exits with a clear error.
- With `PORT=9000`, the app answers on port 9000.

**Merge point.** After T-14.

### Step 3 — Database and authentication (T-15 to T-21)

**Demo.**
- `docker compose run --rm web python manage.py migrate` creates `./var/csflite.db`. Starting the app does not run migrations.
- Local mode: pages open with no login. `/login` and `/logout` return 404.
- Public mode with no password: the container exits with a clear error.
- Public mode with a password: every page redirects to `/login`. A wrong password shows an error. The right one lets you in. A restart keeps you logged in. Logout returns you to `/login`.
- The container refuses to start when `CSFLITE_ALLOWED_HOSTS` holds a non-loopback host and public mode is off, and when debug is on in public mode.

**Merge point.** After T-21.

### Step 4 — Questionnaire (T-22 to T-29)

**Demo.**
- Run the migrate command. Open the empty assessment list. Create an assessment. The preview shows each CSF section with its question count, and "25 questions · 6 screens".
- Answer a section. Each question shows its ID, name, question, evidence prompt, weight, and Yes / Partial / No.
- Next with a blank answer is blocked with an error. The other answers stay.
- Notes are saved. Answers and notes survive a container restart. The list shows progress.
- The last section leads to an "All questions answered" page. Step 5 replaces it.

**Merge point.** After T-29.

### Step 5 — Results, exports and the parity gate (T-30 to T-39)

**Demo.**
- Finish an assessment. The results page shows coverage %, severity counts, coverage per CSF group and the gap heatmap.
- Download both CSVs. With the golden answers entered, a `diff` against `tests/fixtures/golden/` shows nothing.
- Change a weight in `csf_lookup.csv`, rebuild and restart. The old result does not change. A new assessment uses the new weight.

**Merge point.** After T-39.

### Step 6 — Evidence files (T-40 to T-47)

**Demo.**
- Attach a PDF to a question. It appears in the list beside the evidence prompt. Download it under its original name.
- On disk it sits at `./var/evidence/<assessment id>/<random name>.pdf`.
- An `.html` file and a file over 25 MB are rejected. The section's answers stay.
- Remove the file. It leaves the list and the disk.
- Results with evidence attached are identical to results without it.
- In public mode, a download without a login redirects to `/login`.

**Merge point.** After T-47.

### Step 7 — CSV import (T-48 to T-52)

**Demo.**
- Import `tests/fixtures/golden/governance_checklist.csv`. You land on the results page. The exports match the golden files byte for byte.
- Files with a missing row, a repeated row, `yes` in lowercase, or an unknown ID are each rejected with an error that names the subcategories. The assessment list does not change.
- A file that is not a CSV is rejected.

**Merge point.** After T-52.

### Step 8 — Harden the container, add HTTPS rules, add CI guards (T-53 to T-59)

**Demo.**
- `docker compose ps` shows the container healthy. It runs as a non-root user. Poetry is not in the image.
- Public mode: plain HTTP redirects to HTTPS, except `/healthz`. With `X-Forwarded-Proto: https`, responses carry HSTS, and cookies are `Secure`.
- Local mode: no redirect, no HSTS.
- A forced error shows a plain error page with no stack trace.
- A pull request shows the new CI checks. The end-to-end run passes in the hardened container.

**Merge point.** After T-59.

### Step 9 — Retire the CLI (T-60 to T-63)

**Demo.**
- The CLI, `config/path_config.json`, `input/` and `output/` are gone.
- The app runs. The full test suite passes, including all three parity tests.
- `git diff <baseline> -- tools/assess_helpers.py` shows nothing.

**Merge point.** After T-63.

### Step 10 — Rewrite the docs (T-64 to T-69)

**Demo.**
- `docs/GETTING_STARTED.md` works from a fresh clone, up to the results page.
- No current doc tells anyone to run the CLI. ADRs and check records keep their history.

**Merge point.** After T-69. This ends the plan.

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

Tasks named "Failing tests" write the step's tests first. Their check passes only when the new tests exist and fail. The tests are then locked.

| ID | Step | Task | Proven by | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|---|---|
| T-1 | 1 | Record the decisions above. `standards.md`: CO-2 layout, CO-10 web tests and naming, CO-3 note on `tools/report_helpers.py`. `standards-gaps.md`: G-8 partly resolved, naming rules still open. Scope: SC-1 and SC-2 test paths point at `tests/web/`. Design: §13 gains `/logout`, §14 gains the import rules for notes and names, §15 gains `input/` and `output/` | A script confirms each new text and that no other `docs/` file changed | — | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-1` | 3 | todo |
| T-2 | 1 | Name the baseline commit for "`assess_helpers.py` unchanged" in CO-4 and G-9 | A script diffs `tools/assess_helpers.py` against that commit and finds no change | T-1 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-2` | 3 | todo |
| T-3 | 1 | Add Django 5.2.18 and `pytest-django` at exact versions. Nothing else | `poetry check --lock` passes. Both versions are exact | T-2 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-3` | 3 | todo |
| T-4 | 1 | Failing tests: a smoke test in `tests/web/` that loads the Django settings | The test exists and fails | T-3 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-4` | 3 | todo |
| T-5 | 1 | Create `manage.py`, `csflite/` (settings, urls, wsgi), the empty `csflite/assessments/` app and the test settings file. Add `csflite` to `packages`. Settings read `CSFLITE_SECRET_KEY` and `CSFLITE_DEBUG` | `manage.py check` passes. The T-4 test passes | T-4 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-5` | 5 | todo |
| T-6 | 1 | Add `.env.example` and a script that compares the variables read in code with it (CO-20) | The comparison script passes | T-5 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-6` | 3 | todo |
| T-7 | 2 | Failing tests: no secret key fails startup; `/` shows the placeholder; `/healthz` returns `ok`; `localhost` and `127.0.0.1` are accepted; other hosts get 400; the compose file publishes on `127.0.0.1` | The tests exist and fail | T-6 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-7` | 3 | todo |
| T-8 | 2 | Settings: secret key required, debug off by default, only loopback hosts allowed (no setting yet), logs to stdout | The T-7 settings tests pass | T-7 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-8` | 5 | todo |
| T-9 | 2 | Placeholder home page, `/healthz`, base template | The T-7 view tests pass | T-8 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-9` | 5 | todo |
| T-10 | 2 | Add Gunicorn 26.2.0 at an exact version | `poetry check --lock` passes. The version is exact | T-9 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-10` | 3 | todo |
| T-11 | 2 | Simple Dockerfile: one stage, `python:3.12.15-slim`, Poetry installs the app, Gunicorn with one worker on `0.0.0.0:$PORT`, unbuffered output. `.dockerignore` keeps `var/`, `.env`, `.venv` and `.git` out | The image builds | T-10 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-11` | 5 | todo |
| T-12 | 2 | `docker-compose.yml`: one service, `127.0.0.1:${PORT:-8000}:${PORT:-8000}`, `PORT` passed in, secret key from `.env` | The T-7 compose test passes | T-11 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-12` | 3 | todo |
| T-13 | 2 | Container smoke script covering the step 2 demo, and a CI job that builds the image and runs it on every pull request | The smoke script exits 0. The CI job exists | T-12 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-13` | 5 | todo |
| T-14 | 2 | Add `PORT` to `.env.example` | The CO-20 script passes | T-13 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-14` | 3 | todo |
| T-15 | 3 | Failing tests: the three startup guards; fixed database path; SQLite foreign keys on; no migrations at startup; local mode has no login and 404s `/login` and `/logout`; public mode login, wrong password, logout; CSRF on login and logout; compose volume mapping | The tests exist and fail | T-14 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-15` | 3 | todo |
| T-16 | 3 | Settings: `CSFLITE_PUBLIC`, `CSFLITE_PASSWORD`, `CSFLITE_ALLOWED_HOSTS` and the guards (INV-14 b and c, INV-20). SQLite at `/data/csflite.db`. Database-backed sessions. CSRF on | The T-15 settings tests pass | T-15 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-16` | 5 | todo |
| T-17 | 3 | `/login`, the password check, and middleware that sends every page to `/login` in public mode | The T-15 login tests pass | T-16 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-17` | 5 | todo |
| T-18 | 3 | `/logout`: POST only, CSRF-protected, ends the session, redirects to `/login`, public mode only | The T-15 logout tests pass | T-17 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-18` | 3 | todo |
| T-19 | 3 | Compose: mount `./var` at `/data`, pass the new variables. Migrations stay a separate command | The T-15 compose tests pass | T-18 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-19` | 3 | todo |
| T-20 | 3 | Extend the smoke script to the step 3 demo, including login with a saved cookie, a restart, and logout | The smoke script exits 0 | T-19 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-20` | 5 | todo |
| T-21 | 3 | Add the three new variables to `.env.example` | The CO-20 script passes | T-20 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-21` | 3 | todo |
| T-22 | 4 | Failing tests: lookup loaded once from `CSFLITE_CSF_LOOKUP` and never stored in a model; Assessment and Response rules; list, scope and section pages; blanks block progress; only exact responses; nothing defaulted; notes saved | The tests exist and fail | T-21 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-22` | 3 | todo |
| T-23 | 4 | Load `csf_lookup.csv` once at startup from `CSFLITE_CSF_LOOKUP` | The T-22 lookup tests pass (CO-7) | T-22 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-23` | 5 | todo |
| T-24 | 4 | Assessment and Response models and migration. UUID keys, UTC times, one response per subcategory per assessment, cascade delete, unknown subcategory rejected, no tenancy fields | The T-22 model tests pass. No missing migrations | T-23 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-24` | 5 | todo |
| T-25 | 4 | Assessment list (`/`) and scope page (`/assessments/new`) | The T-22 view tests pass | T-24 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-25` | 5 | todo |
| T-26 | 4 | Section pages (`/assessments/<id>/section/<n>`): one CSF group per page, exact responses only, blanks block progress, notes, progress bar and section strip, "All questions answered" end page | The T-22 section tests pass (INV-1, INV-4, F-6) | T-25 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-26` | 5 | todo |
| T-27 | 4 | Add WhiteNoise 6.12.0 at an exact version, and the stylesheet following the prototype layout | The version is exact. The stylesheet is served in the container | T-26 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-27` | 5 | todo |
| T-28 | 4 | Extend the smoke script to the step 4 demo, including a restart | The smoke script exits 0 | T-27 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-28` | 5 | todo |
| T-29 | 4 | Add `CSFLITE_CSF_LOOKUP` to `.env.example` | The CO-20 script passes | T-28 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-29` | 3 | todo |
| T-30 | 5 | Failing tests: `lookup_digest`; Result cannot be updated; row order and display names; `tests/test_report_helpers.py`; results page; export names and columns; the web parity test `tests/web/test_web_golden_pipeline.py`; the reweighting test | The tests exist and fail | T-29 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-30` | 3 | todo |
| T-31 | 5 | Compute `lookup_digest`, the SHA-256 of `csf_lookup.csv`, at startup | The T-30 digest test passes | T-30 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-31` | 3 | todo |
| T-32 | 5 | Result model and migration: both outputs and `lookup_digest`, no updates after save | The T-30 Result tests pass (INV-8, INV-21) | T-31 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-32` | 5 | todo |
| T-33 | 5 | Scoring call: rows from saved answers, sorted by subcategory ID descending, names from the lookup, `assess_helpers` called unchanged, Result saved | The T-30 scoring tests pass (CO-3, CO-6) | T-32 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-33` | 5 | todo |
| T-34 | 5 | `tools/report_helpers.py`: coverage % (earned weight ÷ total weight), coverage per CSF group, severity counts. Pure functions | `tests/test_report_helpers.py` passes (CO-10) | T-33 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-34` | 5 | todo |
| T-35 | 5 | Results page from the saved Result, never re-scored. Replaces the "All questions answered" page. Start over link | The T-30 results tests pass | T-34 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-35` | 5 | todo |
| T-36 | 5 | CSV export route: the saved Result through `write_to_csv()` to a temporary file, streamed back with the exact file names. No notes or evidence columns | The T-30 export tests pass (CO-9, CO-13) | T-35 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-36` | 5 | todo |
| T-37 | 5 | Parity gate: the web parity test passes. Golden answers entered through the web form give byte-identical exports | `tests/web/test_web_golden_pipeline.py` passes (SC-2, INV-9) | T-36 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-37` | 5 | todo |
| T-38 | 5 | Reweighting: a past Result does not change when the lookup changes | The reweighting test passes (SC-4) | T-37 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-38` | 5 | todo |
| T-39 | 5 | Extend the smoke script: golden answers in the container, download both files, diff against the fixtures | The smoke script exits 0 | T-38 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-39` | 5 | todo |
| T-40 | 6 | Failing tests: storage key format; allowed extensions and size; rejected file keeps answers; download as attachment; evidence must match the assessment; login applies; remove deletes row and file; response delete removes files; parity with evidence | The tests exist and fail | T-39 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-40` | 3 | todo |
| T-41 | 6 | Evidence model and migration. Storage under `CSFLITE_MEDIA_ROOT` as `<assessment id>/<random name>.<ext>`. Original name in the database only | The T-40 storage tests pass (INV-12, INV-21) | T-40 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-41` | 5 | todo |
| T-42 | 6 | Upload on the section page: 9 extensions, at most 25 MB, errors keep the answers | The T-40 upload tests pass (INV-3, F-8) | T-41 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-42` | 5 | todo |
| T-43 | 6 | Download view: streamed attachment, safely encoded file name, evidence must belong to the assessment in the URL, login applies, no public media URL | The T-40 download tests pass (INV-11) | T-42 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-43` | 5 | todo |
| T-44 | 6 | Remove: POST only, deletes row and file. Deleting a response deletes its files | The T-40 remove tests pass (INV-13, INV-22) | T-43 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-44` | 5 | todo |
| T-45 | 6 | Parity with evidence attached to several questions | The T-40 parity case passes (SC-5, INV-6) | T-44 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-45` | 5 | todo |
| T-46 | 6 | Extend the smoke script to the step 6 demo | The smoke script exits 0 | T-45 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-46` | 5 | todo |
| T-47 | 6 | Add `CSFLITE_MEDIA_ROOT` to `.env.example` | The CO-20 script passes | T-46 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-47` | 3 | todo |
| T-48 | 7 | Failing tests: readable CSV with required columns; all 25 exactly once; exact responses; unknown ID rejected by the scoring guard; nothing left after any failure; errors name the subcategories; notes imported; names from the lookup; `tests/web/test_web_import.py` parity | The tests exist and fail | T-47 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-48` | 3 | todo |
| T-49 | 7 | Import page (`/assessments/import`): organization name and file, with the form checks | The T-48 form tests pass (INV-1, INV-2, F-7) | T-48 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-49` | 5 | todo |
| T-50 | 7 | Score and save in one transaction: assessment, answers with notes, Result. Names from the lookup | The T-48 save tests pass | T-49 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-50` | 5 | todo |
| T-51 | 7 | Import parity: the golden checklist imported gives byte-identical exports | `tests/web/test_web_import.py` passes (SC-2) | T-50 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-51` | 5 | todo |
| T-52 | 7 | Extend the smoke script to the step 7 demo | The smoke script exits 0 | T-51 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-52` | 5 | todo |
| T-53 | 8 | Failing tests: HTTPS settings in both modes; redirect with the `/healthz` exemption; HSTS value; error page without a trace; log marker test | The tests exist and fail | T-52 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-53` | 3 | todo |
| T-54 | 8 | HTTPS rules in public mode only: redirect except `/healthz`, `Secure` cookies, HSTS one year without `includeSubDomains` or `preload`, trust `X-Forwarded-Proto` | The T-53 HTTPS tests pass (INV-30, SC-6) | T-53 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-54` | 5 | todo |
| T-55 | 8 | Plain error page with no details | The T-53 error page test passes (F-4) | T-54 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-55` | 3 | todo |
| T-56 | 8 | Hardened Dockerfile: two stages, Poetry pinned and only in the build stage, non-root user, `HEALTHCHECK` on `/healthz` | The smoke script checks user, Poetry absent and health status (INV-26, CO-12) | T-55 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-56` | 5 | todo |
| T-57 | 8 | Code-rule checks in CI: Ruff bans `boto3` (CO-17) and CLI imports from `tools/` (CO-19); no missing migrations (CO-14); no `package.json` (CO-16); no task-queue packages (CO-18); `CSFLITE_` prefix (CO-8); no compliance claims in exports or reports (INV-29) | Each check runs and passes | T-56 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-57` | 5 | todo |
| T-58 | 8 | CI scans: `osv-scanner` for dependencies (INV-28), `gitleaks` over the full history (INV-18). Poetry pinned in CI | Both jobs exist and pass | T-57 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-58` | 5 | todo |
| T-59 | 8 | End-to-end run in a fresh hardened container: every section, evidence, results, exports diffed against golden, then public mode with login and logout | The run passes (SC-1, SC-3) | T-58 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-59` | 5 | todo |
| T-60 | 9 | Delete `tools/governance_check.py`, `tests/test_governance_check.py`, `config/path_config.json`, `input/` and `output/` | The three parity tests pass first. The files are gone | T-37, T-45, T-51, T-59 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-60` | 3 | todo |
| T-61 | 9 | Delete `get_paths()`, its `__all__` entry and its two tests | The full test suite passes | T-60 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-61` | 3 | todo |
| T-62 | 9 | Remove the Ruff ban on CLI imports (CO-19) | Ruff passes | T-61 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-62` | 3 | todo |
| T-63 | 9 | Sweep: no code, test or config file names the CLI, `path_config` or `get_paths()`. `assess_helpers.py` matches the baseline | A name search and the baseline diff (CO-4) | T-62 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-63` | 3 | todo |
| T-64 | 10 | Spec brief: rewrite §2, the §3 path configuration section, §4, §5 with its boundary rules, §6 and §7 for the web app. Closes G-5 | A script confirms the sections and that they no longer describe the CLI | T-63 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-64` | 3 | todo |
| T-65 | 10 | Rewrite `docs/GETTING_STARTED.md`: `.env`, `docker compose up`, migrate, first assessment, public mode behind a TLS proxy | A script checks the sections. The T-59 run uses the same commands | T-64 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-65` | 3 | todo |
| T-66 | 10 | Update `README.md` and `docs/CONTRIBUTING.md` for the web app | A script confirms neither tells anyone to run the CLI | T-65 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-66` | 3 | todo |
| T-67 | 10 | Rewrite the Architecture section of `AGENTS.md` for the web app and the CO-2 layout | A script confirms the CLI section is gone and the layout is described | T-66 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-67` | 3 | todo |
| T-68 | 10 | `standards.md`: rows built in this plan move from `unbuilt` to `installed`. CO-19 retired. CO-10 rewritten | A script compares row statuses with this plan | T-67 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-68` | 3 | todo |
| T-69 | 10 | Confirm that only the files listed in "Files this plan changes outside code" changed | A script compares changed files with the list | T-68 | `bash harness/plans/phase4-web-interface/phase4-web-interface.check.sh T-69` | 3 | todo |

## How the tasks cover the scope

| Success criterion | Tasks |
|---|---|
| SC-1 An assessment completes end to end in the browser | T-59 |
| SC-2 Web output is byte-identical to the golden fixtures | T-37, T-51 |
| SC-3 The container starts from `docker compose up` with no host Python | T-13, T-59 |
| SC-4 A past result does not change when the lookup is reweighted | T-38 |
| SC-5 Evidence is reachable only through the app and never changes a score | T-43, T-45 |
| SC-6 Public mode refuses to start without a password, and redirects HTTP to HTTPS | T-16, T-54 |

| Deliverable | Tasks |
|---|---|
| D-1 Web questionnaire | T-22 to T-29 |
| D-2 Evidence upload | T-40 to T-47 |
| D-3 Report and heatmap | T-30 to T-39 |
| D-4 Persistence | T-16, T-24, T-32, T-41 |
| D-5 CSV import | T-48 to T-52 |
| D-6 Container and local profile | T-7 to T-14, T-56 |
| D-7 Network runs | T-16, T-54, T-65 |
| D-8 Public mode | T-15 to T-21, T-54 |
| D-9 Retire the CLI | T-60, T-63 |
| D-10 Retire path config | T-60, T-61 |
| D-11 Rewrite spec brief sections | T-64 |

## Rules from the standards record

CSFLite has no ruleset. These are the `docs/specs/standards.md` rows the scope covers (scope §2), and where each is built or checked.

| Rule | Tasks | How it is checked |
|---|---|---|
| CO-1 Organization data under `./var` at `/data` | T-19 | Compose test, smoke script |
| CO-2 Django layout | T-1, T-5 | `manage.py check`, layout recorded |
| CO-3 Scoring only in `assess_helpers.py` | T-1, T-33, T-34 | Scoring tests, parity tests |
| CO-4 `assess_helpers.py` unchanged | T-2, T-63 | Baseline diff. Also the gate |
| CO-5 Intake checks in form and import; unknown ID in scoring | T-26, T-49, T-50 | View and import tests |
| CO-6 Sort rows, names from the lookup | T-33, T-37 | Web parity test |
| CO-7 Lookup loaded once, never in the database | T-23 | Lookup tests |
| CO-8 `CSFLITE_` prefix | T-57 | CI check |
| CO-9 Export file names | T-36 | Export tests |
| CO-10 Tests mirror `tools/`; web tests in `tests/web/` | T-1, T-34, T-68 | `tests/test_report_helpers.py` exists |
| CO-11 Black, Ruff, Bandit | Every task | The gate |
| CO-12 Exact pins | T-3, T-10, T-27, T-56, T-58 | Lock checks |
| CO-13 Exports written by `write_to_csv()` | T-36 | Export tests, parity tests |
| CO-14 Every schema change is a migration | T-24, T-32, T-41, T-57 | No missing migrations |
| CO-15 Checklist template frozen | — | Existing test, in the gate |
| CO-16 No JavaScript framework or build step | T-57 | CI check |
| CO-17 No cloud SDK | T-57 | Ruff ban |
| CO-18 No task queues | T-57 | Lock file check |
| CO-19 No CLI imports from `tools/` | T-57, T-62 | Ruff ban, removed after the CLI |
| CO-20 Variables listed in `.env.example` | T-6, T-14, T-21, T-29, T-47 | Comparison script |
| INV-1 Exact responses, no blanks, no defaults | T-26, T-49 | View and import tests |
| INV-2 Import: all 25 once, nothing left on failure | T-49, T-50 | Import tests |
| INV-3 Evidence extensions and size | T-42 | Upload tests |
| INV-4 Subcategory IDs checked against the lookup | T-24, T-26 | Model and view tests |
| INV-5 Scoring rules | — | Existing tests, in the gate |
| INV-6 Evidence never affects scoring | T-45 | Parity with evidence |
| INV-7 A Result needs all 25 answers | T-33 | Scoring tests. Missing rows: G-19 |
| INV-8 Results never change | T-32, T-38 | Result and reweighting tests |
| INV-9 Byte-identical exports | T-37, T-45, T-51 | Parity tests |
| INV-10 Lookup file passes its tests | T-23 | Existing test, in the gate |
| INV-27 IDs checked against CSWP 29 | — | Existing test checks the ID format only. No task in this plan |
| INV-11 Evidence download only through the app | T-43 | Download tests |
| INV-12 Random storage names | T-41 | Storage tests |
| INV-13 Remove is a POST and deletes the file | T-44 | Remove tests |
| INV-14 Startup guards | T-8, T-16 | Settings tests, smoke script |
| INV-15 `127.0.0.1` only, loopback hosts, 400 for others | T-7, T-12, T-13 | Compose test, smoke script |
| INV-17 Login on every page in public mode | T-17 | Login tests |
| INV-18 Secrets only from the environment, none in history | T-58 | `gitleaks` |
| INV-19 CSRF on every POST | T-16, T-18 | Settings and logout tests |
| INV-20 No debug in public mode | T-16 | Settings tests |
| INV-30 HTTPS in public mode | T-54 | HTTPS tests |
| INV-21 UUID keys, UTC times | T-24, T-32, T-41 | Model tests |
| INV-22 Cascading deletes and file removal | T-24, T-44 | Model and remove tests |
| INV-23 SQLite foreign keys on | T-16 | Settings test |
| INV-24 CI required before merge | — | A GitHub setting. A person checks it (G-16) |
| INV-25 Migrations never at startup | T-19 | Startup test |
| INV-26 Hardened container | T-11, T-56 | Smoke script |
| INV-28 No critical vulnerable dependency | T-58 | `osv-scanner` |
| INV-29 No compliance claims | T-57 | CI check |

## Not in this plan

- **SOC 2 and HIPAA tracks.** Phase 5 (NG-1).
- **User accounts, roles, tenancy.** Out of Phase 4 (NG-2, G-1). No tenancy fields in the models.
- **Hosted profiles, object storage, Postgres.** Phase 7 (NG-3, ADR-0011).
- **A template for network runs.** CSFLite ships none (ADR-0011).
- **Encryption at rest and malware scanning of evidence.** The operator's responsibility (design §18, OI-7).
- **INV-16.** Deferred to Phase 7 (ADR-0011).
- **The roadmap's Phase 4 status.** The architect updates it at release approval.
- **Renaming the root `templates/` folder.**

## Open items for the architect

Settle these before the check script and gate are written. Each names the task it affects.

**Process**

| ID | Item | Affects |
|---|---|---|
| P-1 | T-1 changes the "Checked by" path of scope SC-1 and SC-2. The criteria stay the same. Is that a scope change that needs a decision record under rule P-9? | T-1 |
| P-2 | `/logout` is treated as part of D-8, so no ADR. Confirm | T-18 |
| P-3 | Deleting `input/` and `output/` is not in design §15. T-1 adds it there. Confirm no ADR is needed | T-1, T-60 |
| P-4 | Each step is merged to `master` by its own pull request. `approve.sh` and `mark-done.sh` expect one branch per plan. Confirm the branch carries on after each merge | All |

**Per step**

| ID | Item | My recommendation | Affects |
|---|---|---|---|
| G-9 | Baseline commit for "`assess_helpers.py` unchanged" | The current `master` commit `8a7e87f` | T-2 |
| G-8 (rest) | Python naming rules beyond Black and Ruff | Leave open | T-1 |
| G-10 | Does `/healthz` skip the login? What does it check? On a network run, a health check to `localhost` fails the host check | Skip the login. Return `ok` without touching the database. Always allow the loopback names for `/healthz` | T-9, T-17, T-56 |
| G-17 | Error page, and behaviour when the database is unreachable | A plain 500 page with no details | T-55 |
| G-18 | What happens if `csf_lookup.csv` is bad at startup | Refuse to start | T-23 |
| G-12 | When an assessment's status changes, whether a finished one can be edited, when a Result is created | Decide before step 4 | T-24, T-33, T-50 |
| G-3 | One Result per assessment, or many | Follow the schema: many, the latest counts | T-32 |
| G-11 | Transactions for import and evidence removal | Import in one transaction. Delete the row, then the file | T-44, T-50 |
| G-2 | Evidence storage path | Follow the design: `<assessment id>/<random name>.<ext>` | T-41 |
| G-19 | Results requested with fewer than 25 answers | Refuse, and name the missing subcategories | T-33 |
| OI-3 | How the password is compared | Decide before step 3 | T-17 |
| OI-4 | Cookie flags beyond `Secure`, and session lifetime | Decide before step 3 | T-16, T-54 |
| OI-5 | Login rate limit | Decide before step 3 | T-17 |
| F-12 | What happens on a wrong password | Decide before step 3 | T-17 |
| OI-6 | Upload checks beyond the extension | Decide before step 6 | T-42 |
| G-22 | Files per response, upload memory settings, import file size, list pagination | Decide before step 4 | T-25, T-42, T-49 |
| OI-13 | CI actions pinned by tag, not commit | Decide before step 8 | T-58 |
| G-16 | Making CI a required check is a GitHub setting | A person checks it | INV-24 |
| SC-1 tool | End-to-end run with Django's test client or a real browser | Django's test client. There is no JavaScript to test | T-59 |
