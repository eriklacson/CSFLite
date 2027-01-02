---
reviewed: commit range 87e2e6a..ea22847 on branch feat/phase4-web-interface (plan phase4-web-interface, steps 1 and 2, T-1 to T-19, amendment 1, and the later .gitignore and .dockerignore edit)
reviewer: architecture
verdict: findings
findings_count: 10
date: 2026-12-28
review_file: docs/specs/checks/CHK-0011-phase4-steps1-2-review.md
---

# Review: Phase 4 steps 1 and 2

Verdict: findings. The most important one is that Gunicorn's error log goes to stderr (the error output stream), but INV-26 says logs must go to stdout (the normal output stream).

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | invariant_violation | block | Fixed | Gunicorn's error log goes to stderr, not stdout (INV-26) |
| F-2 | unstandardized_pattern | flag | Fixed | The test-only settings file ships in the runtime image and can be selected to start without a secret key |
| F-3 | unstandardized_pattern | flag | Fixed | Gunicorn's control socket is left on by default, and no record lists it |
| F-4 | standard_violation | flag | Fixed | New MUST clauses in INV-26 are not marked as approved, and step 2 decisions have no decision record |
| F-5 | unstandardized_pattern | flag | Fixed | The records say Actions are pinned to full release tags, but `claude.yml` is not |
| F-6 | unstandardized_pattern | flag | Fixed | The new CI jobs run on `ubuntu-latest` |
| F-7 | unstandardized_pattern | flag | Fixed | A new test imports PyYAML, which the project does not declare |
| F-8 | unstandardized_pattern | flag | Fixed | The Dockerfile does not build the way design §12 describes |
| F-9 | missing_required_element | flag | Fixed | Record text is stale or now false after this change |
| F-10 | missing_required_element | flag | Fixed | The scope still says CO-2 has no rule and leaves it out |

## Findings

### F-1 — invariant_violation — block

- Status: Fixed
- Location: `Dockerfile` lines 49 and 50
- Decision: Gunicorn starts with `--access-logfile - --error-logfile -`. The comment above it says "Logs go to stdout (INV-26)".
- Rule checked: INV-26 in `docs/specs/standards.md`: "Logs **MUST** go unbuffered to stdout". `standards.md` §4 "Log destination" and design §12 say the same. In Gunicorn, `-` means stdout for the access log but stderr for the error log. I read this in the installed Gunicorn 26.2.0 source (`gunicorn/glogging.py`, lines 219 to 227 and 429 to 437). The error log is set up with no stream, so Python's handler writes to stderr. I did not run the container.
- Why it matters: startup messages, worker crashes and server errors go to the other stream. Docker keeps both streams, so nothing is lost there. The rule still names stdout, and no test or smoke check looks at Gunicorn's streams. `tests/web/test_config.py` checks Django's logging only.
- Recommendation: send the error log to stdout, for example by ending the command with `2>&1`, and add a smoke check for it. Or the architect amends INV-26 to allow stderr.
- Resolution: Fixed in commit ecdc020, merged in PR #103.

### F-2 — unstandardized_pattern — flag

- Status: Fixed
- Location: `Dockerfile` lines 28 and 38; `csflite/settings_test.py`; `.dockerignore`
- Decision: the image copies all of `csflite/`, so `settings_test.py` is in it. `manage.py` and `wsgi.py` only set `DJANGO_SETTINGS_MODULE` when it is not already set. Setting it to `csflite.settings_test` starts the app without `CSFLITE_SECRET_KEY`, using a random key.
- Rule checked: no rule covers test-only files in the image. CO-2 and ADR-0013 call the file test-only. INV-14 (a) says the app **MUST** exit when the secret key is unset. The default settings do that. The test settings skip it. CO-8 and CO-20 cover environment variables, but do not say whether framework variables such as `DJANGO_SETTINGS_MODULE` count. It is not in `.env.example`.
- Why it matters: the shipped image holds a second settings file that turns off a startup guard. An operator has to choose it on purpose. `.dockerignore` already leaves out `tests/`, so test code was meant to stay out.
- Recommendation: leave `csflite/settings_test.py` out of the image, or record that it may ship.
- Resolution: Fixed in commit ecdc020, merged in PR #103.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `Dockerfile` line 50; `pyproject.toml` (`gunicorn = "26.2.0"`)
- Decision: Gunicorn 26.2.0 turns on a "control socket" by default. This is a local socket that can manage the running server, including worker count, reload and shutdown. The start command does not set or disable it.
- Rule checked: no rule covers this. `architecture.md` §3 and §4, design §7 and §12, and INV-26 do not mention it. I read the default in `gunicorn/config.py` and `gunicorn/ctl/server.py`.
- Why it matters: it is a management interface that nobody decided on. In this image the `csflite` user has no home folder, so by my reading of the source the socket fails to open and logs an error at each start. I did not run the container to confirm that. If the home folder or `XDG_RUNTIME_DIR` becomes writable, the socket opens.
- Recommendation: add `--no-control-socket` to the command, or record that the interface is wanted.
- Resolution: Fixed in commit ecdc020, merged in PR #103.

### F-4 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md` INV-26 and INV-17; `docs/specs/standards-gaps.md` G-10; `docs/specs/architecture.md` OI-13; `docs/specs/adr/`
- Decision: T-10 added two MUST clauses to INV-26. The health check sends a `Host` from `CSFLITE_ALLOWED_HOSTS`, and `/healthz` returns `ok` without touching the database. It also exempted `/healthz` from the login (INV-17) and set a pinning policy for CI (OI-13). None of these has an ADR.
- Rule checked: the "Derivation" note at the top of `standards.md`. A rule no source contains is marked "Proposed (not derived)", or "Approved (not derived, architect date)" once approved, with its reason. The INV-26 clauses carry neither mark. Design §12 says only "`HEALTHCHECK` against `/healthz`". `AGENTS.md` (APPROVE stage) says the architect records significant decisions as ADRs. The INV-17 amendment is marked, and the plan records it as decided on 2026-12-23. The plan's open-items table (line 435) says the database question was "Still open", with a recommendation of "no". I found no later record of the architect's answer, although G-10 is now marked RESOLVED.
- Why it matters: a login exemption and two new MUST rules rest only on the record text itself.
- Recommendation: confirm the database answer. Mark the INV-26 clauses as approved, with a reason. Decide whether the G-10 and OI-13 decisions need an ADR, as ADR-0013 did for step 1.
- Resolution: Records fixed in commit 1a3c2e0, merged in PR #103.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/architecture.md` §3 CI row and OI-13; `.github/workflows/claude.yml` lines 29 and 35
- Decision: OI-13 is marked RESOLVED: "GitHub Actions are pinned to full release tags ... not to a major tag or a commit."
- Rule checked: a claim in a record must be backed by a rule, a decision record or code. The code does not back this one for every workflow. `claude.yml` uses `actions/checkout@v4`, a major tag, and pins `claude-code-action` to a commit. This file was not changed in this range. CO-12 says CI tools **MUST** be pinned. It does not say whether this comment-triggered workflow is CI. If it is, the `@v4` line is a `block` against CO-12.
- Why it matters: the record says a gap is closed when part of it is still open.
- Recommendation: pin `claude.yml` the same way, or narrow OI-13 and the CI row to the lint, container and security workflows.
- Resolution: Fixed in commit ecdc020, merged in PR #103.

### F-6 — unstandardized_pattern — flag

- Status: Fixed
- Location: `.github/workflows/container.yaml` line 12; `.github/workflows/security.yaml` lines 15 and 26
- Decision: the new jobs run on `ubuntu-latest`. The smoke check also uses that runner's own Docker Compose and `python3`, with no version set.
- Rule checked: CO-12 says "Poetry and CI tools **MUST** be pinned, never `latest`." No rule says whether the runner image counts as a CI tool. The older `python-lint.yaml` already used it.
- Why it matters: the runner and its tools can change without any change in the repository. If the architect reads CO-12 as covering runners, this is a `block`.
- Recommendation: pin the runner to a release such as `ubuntu-24.04`, or record that runner labels are outside CO-12.
- Resolution: Fixed in commit ecdc020, merged in PR #103.

### F-7 — unstandardized_pattern — flag

- Status: Fixed
- Location: `tests/web/test_compose.py` line 11; `pyproject.toml` dev group
- Decision: the test imports `yaml`. PyYAML is in `poetry.lock` only because another development tool depends on it. `pyproject.toml` does not list it.
- Rule checked: no rule covers relying on an indirect dependency. CO-12 pins runtime packages, and this is test-only. AD-11 says every dependency is pinned, and the lock file does hold a version (6.0.3).
- Why it matters: if the other tool drops PyYAML, this test stops working. It is a locked test, so it could not be edited.
- Recommendation: add PyYAML to the dev group at an exact version, as was done for `pytest-django`.
- Resolution: Fixed in commit ecdc020, merged in PR #103.

### F-8 — unstandardized_pattern — flag

- Status: Fixed
- Location: `Dockerfile` lines 4 to 24; design §12, second bullet
- Decision: the build stage runs `poetry install --only main` into `/opt/venv`, and that folder is copied to the runtime stage.
- Rule checked: design §12 says "Poetry exports to requirements in the build stage". The code does not do that. INV-26 itself is met on this point, because Poetry is not in the runtime layer. INV-26 names design §12 as its review checklist.
- Why it matters: the design and the code disagree, and no record says which is right.
- Recommendation: update design §12, or change the Dockerfile.
- Resolution: Records fixed in commit 1a3c2e0, merged in PR #103.

### F-9 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/standards.md`, `docs/specs/standards-gaps.md`, `docs/specs/architecture.md`
- Decision: the change updated some rows but left these.
  - `standards.md` CO-12: "Poetry in CI is not pinned". It is now pinned to 2.4.3.
  - `standards.md` CO-20: "There is no `.env.example` yet". There is one.
  - `standards.md` INV-18: "No history scan", gitleaks "proposed", debt tracked as TD-3. gitleaks now runs, and TD-3 is closed.
  - `standards.md` INV-28: the job should fail "on critical findings". `security.yaml` fails on any known vulnerability, which is stricter.
  - `standards.md` §7: "CO-2 has no rule". T-1 gave it one. The derived and approved counts did not change with it.
  - `standards-gaps.md` §4: OI-13 is still listed as open.
  - `architecture.md` §3 introduction: "One row is UNVERIFIED and one is PARTIAL". Both rows are now CONFIRMED.
  - `architecture.md` §8: "Thirteen open gaps". With OI-13 resolved there are twelve. The OI-13 resolution also sits in the "Blocks" column, and its example tag (`v4.2.2`) is not the one used (`v7.0.1`).
- Rule checked: no rule ID covers this. The reviewer's source-code rule says a disagreement between a record and the code is a finding. CHK-0010 F-16 raised the same kind of gap. T-89 moves install statuses and counts, but its text does not cover these sentences.
- Why it matters: the next reader would think there is no history scan and no Poetry pin.
- Recommendation: fix these now, or add them to T-89 by name. For INV-28, decide whether the rule or the job is right.
- Resolution: Records fixed in commit 1a3c2e0, merged in PR #103.

### F-10 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/phase-4/web-interface-scope.md` §2, line 28 and the row table
- Decision: T-1 gave CO-2 a MUST rule. The scope still says it covers every CO and INV row "except INV-16 ... and CO-2 (no rule yet, G-8)", and its table has no CO-2 row.
- Rule checked: the scope's statement disagrees with `standards.md` CO-2. P-9 in `harness/rules.md` says every scope change has an accepted decision record (unbuilt). The plan's rules table already includes CO-2.
- Why it matters: the scope says a rule in force is not part of this work.
- Recommendation: add CO-2 to scope §2, with the decision recorded.
- Resolution: Records fixed in commit 1a3c2e0, merged in PR #103.

## What was checked

Paths in this review are relative to `/home/user/CSFLite`.

Records and rules read: `standards.md` (all rows), `standards-gaps.md`, `architecture.md`, the Phase 4 design and scope, ADR-0013, ADR-0014, the approved plan, its gate file, `harness/rules.md`, `AGENTS.md` and CHK-0010. `standards.md` has no section titled "Review checklist". `schema.md` was not needed, because no table was added.

Passed:

- CO-1: no organization data is written yet, and no database is configured.
- CO-2: `csflite/`, `csflite/assessments/`, `manage.py` and `settings_test.py` sit where the rule says.
- CO-3, CO-4: no scoring code was added. The range does not touch `tools/`.
- CO-8: the app's own variables use the `CSFLITE_` prefix, plus `PORT`. See F-2 for `DJANGO_SETTINGS_MODULE`.
- CO-10: the new web tests are in `tests/web/`, and no file name repeats an existing one. `tests/container/smoke.py` is a demo script that the plan names.
- CO-12: Django 5.2.20 (still 5.2 LTS), Gunicorn 26.2.0, `pytest-django` 4.14.0, the base image, Poetry 2.4.3, gitleaks 8.30.1 and osv-scanner 2.8.1 are pinned. See F-6 for the runner.
- CO-16: no `package.json` and no JavaScript.
- CO-17, CO-18, CO-19: no cloud SDK, no task queue, no import from the CLI.
- CO-20: the `CSFLITE_` variables read in `csflite/` and `PORT` are in `.env.example`, with no values.
- INV-14 (a): the default settings exit without a secret key. See F-2. Parts (b) and (c) belong to step 3.
- INV-15: Compose publishes on `127.0.0.1` only. Only loopback hosts are allowed, and other hosts get 400.
- INV-18: no secret value is in the diff. The history scan runs on the full history.
- INV-19: `CsrfViewMiddleware` is enabled.
- INV-25: nothing runs migrations at startup.
- INV-26: two stages, non-root user, no Poetry at runtime, one worker on `0.0.0.0:$PORT`, `HEALTHCHECK` on `/healthz`, and `/healthz` uses no database. Logs: see F-1.
- INV-27: the fixture holds 106 IDs, names its source, and the test compares the lookup with it. I did not check the fixture against the NIST publication.
- INV-28: the scan job exists. See F-9 for its threshold.
- INV-10, INV-29: the lookup test remains, and the placeholder page makes no compliance claim.
- Standards §4: the new code logs no secret value.
- `architecture.md` §3: the Django, `pytest-django`, container, gitleaks and osv-scanner rows match the code.
- ADR-0013 covers the step 1 decisions that CHK-0010 F-8 to F-10 raised.
- ADR-0014 records the override for the plan amendment, and the changes to the plan and check script match its description.
- `docs/` files changed in the range are ones the plan lists.

Notes for later steps, not counted as findings:

- `csflite/healthcheck.py` sends `localhost` when every allowed host is a wildcard. Step 3 should check this, because INV-26 says the `Host` comes from the list.
- The plan's step 3 demo runs `docker compose run --rm web ...`. The Compose service is named `csflite`.
- `DEFAULT_AUTO_FIELD` is set to `BigAutoField` (integer keys). INV-21 requires UUID keys, so each new model must set its own.
- `pytest` is still a main dependency, so the runtime image includes it. This is tracked as TD-1, "move to dev-only in Phase 4". I saw no task for it in steps 1 to 19.
- I saw no `CHK` record for a review of step 1. `AGENTS.md` requires a review of the change per scope, so this run may serve as it.

Not verified: I had no shell. I did not run the tests, Black, Ruff, Bandit or the container. I did not run `git diff 20299b4` for CO-4, and I did not check the approval hashes. I did not check the release dates or vulnerability counts that the records state.
