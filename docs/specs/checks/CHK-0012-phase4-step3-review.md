---
reviewed: branch feat/phase4-web-interface, commits a1bb97f..a07453a (plan phase4-web-interface, Step 3, T-21 to T-28)
reviewer: architecture
verdict: findings
findings_count: 6
date: 2026-12-28
review_file: docs/specs/checks/CHK-0012-phase4-step3-review.md
---

# Review: Phase 4 Step 3, database and authentication

The change has findings, all of severity flag. I found no invariant violation. The most important finding is that the step's demo cannot run on a fresh Linux clone: no record decides how an operator prepares `./var`, and the smoke script avoids the real `./var` mount, so CI never tests it (F-1).

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Fixed | No rule or record says how `./var` is created and given to uid 10001. The demo's `migrate` fails on a fresh Linux clone, and the smoke script tests a temporary folder instead of `./var` |
| F-2 | unstandardized_pattern | flag | Fixed | The proposed fix edits two locked test files. The T-23 and T-24 checks fail until the architect decides |
| F-3 | unstandardized_pattern | flag | Accepted | The login limit uses fixed clock minutes. The §6 rule does not say whether "per minute" means a clock minute or any 60 seconds |
| F-4 | missing_required_element | flag | Open | `schema.md` §3 still says the session backend is UNSPECIFIED. The code now stores sessions in the database and adds the `django_session` table |
| F-5 | unstandardized_pattern | flag | Open | T-25 settings were built during T-23. T-23's locked tests depend on T-25 work, which breaks the "tasks in order" rule |
| F-6 | missing_required_element | flag | Open | The plan's Step 3 demo names a Compose service `web`. The service is `csflite` |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docker-compose.yml` (volume `./var:/data`); `Dockerfile` lines 31 to 34; `tests/container/smoke.py` `prepare_data_dir()` (around diff line 608); plan Step 3 demo, first bullet.
- Decision: `./var` is bind-mounted at `/data`. A bind mount is a host folder shared into the container. The container runs as uid 10001. The image creates `/data` owned by `csflite`, but a bind mount hides that folder. On Linux, when `./var` does not exist, Docker creates it owned by root. uid 10001 then cannot write `csflite.db`. The smoke script mounts a new temporary folder set to mode 0777 through an override file. So neither CI nor the smoke check ever runs the real `./var` mount.
- Rule checked: CO-1 in `docs/specs/standards.md` says organization data MUST live under `./var`, mounted at `/data`. The mount itself conforms. Design §11 says Compose is used "because the volume mount and environment are the part users get wrong". No rule, record or ADR says who creates `./var`, with which owner or mode. `standards-gaps.md` has no gap for it. The caller also reported this as a known open question.
- Why it matters: the plan's demo ("`migrate` creates `./var/csflite.db`") fails on a fresh Linux clone. The check that proves the demo does not use the path an operator uses. So the failure cannot show up in CI.
- Recommendation: the architect decides how `./var` is prepared. Options include a committed `var/.gitkeep` (though git does not keep the owner), a documented `mkdir` and `chown` step, or a named volume. Record the decision as a gap resolution or an ADR. Then decide whether the smoke check should also run once against the real `./var` mount.
- Resolution: Architect decision: document the setup. `docs/GETTING_STARTED.md` now has the `var` steps.

### F-2 — unstandardized_pattern — flag

- Status: Fixed
- Location: `tests/web/test_login.py` line 13 (`HTTPS` dict) and `test_a_login_with_a_csrf_token_works`; `tests/web/test_logout.py` line 6, `test_logout_without_a_csrf_token_is_refused` and `test_logout_with_a_csrf_token_works`.
- Decision: three locked tests fail. Django's test client sends no `Host` header, so in HTTPS mode `get_host()` returns `testserver:80`. The `Origin: https://testserver` the tests send then does not match. The proposed fix adds `"HTTP_HOST": "testserver"` to both `HTTPS` dicts.
- Rule checked: AGENTS.md says a task's tests are "then locked" once written and run, and P-3 in `harness/rules.md` says tests do not change after their hash is taken. P-3 is `unbuilt`, and no tests hash exists yet. No rule covers fixing a defect in a locked test before the hash mechanism exists. Amendment 1 (ADR-0014) set the precedent of a one-time override by the architect. I read the production code path. A browser behind a proxy sends `Host` without `:80`, so the defect is in the test setup, not in `views.py` or `settings.py`.
- Why it matters: until the architect decides, the T-23 and T-24 checks cannot pass. Under P-1 neither task is done, and neither is any task after them. An edit to a locked test made without a decision would set a precedent quietly.
- Recommendation: the architect decides whether to allow this test edit as a recorded one-time override, for example a plan amendment or an ADR like ADR-0014. The decision should say whether the change is limited to the `Host` header.
- Resolution: The architect approved the one-line test fix on 2026-12-28 (commit e9ee027).

### F-3 — unstandardized_pattern — flag

- Status: Accepted
- Location: `csflite/assessments/views.py` `_failures_key()` and `login()`.
- Decision: wrong passwords are counted per clock minute (`int(time.time() // 60)`). Each new minute starts from zero. So up to 20 wrong passwords can get through in about two seconds across a minute boundary: 10 at :59 and 10 at :00.
- Rule checked: §6 in `docs/specs/standards.md` says `/login` MUST accept "at most 10 wrong passwords per minute, counted across the whole app", and then 429 "until the minute ends". The words "until the minute ends" fit a clock minute. "At most 10 per minute" can also be read as any 60 seconds. The rule does not choose. The rest of the rule conforms: the count is app-wide, it uses the local-memory cache, the password is not checked once the limit is reached, and right passwords do not count.
- Why it matters: a one-sentence reading of the rule becomes a precedent for how limits are counted. A later limit might copy it.
- Recommendation: the architect confirms that a clock minute is the intended reading and, if so, writes it into §6. Otherwise, change the counter.
- Resolution: The architect accepted the limit counted per clock minute (PR #104).

### F-4 — missing_required_element — flag

- Status: Open
- Location: `csflite/settings.py` (`SESSION_ENGINE = "django.contrib.sessions.backends.db"`, `django.contrib.sessions` in `INSTALLED_APPS`, `CACHES`); `docs/specs/schema.md` §3 "Session storage" row; `docs/specs/architecture.md` §3.
- Decision: sessions are stored in SQLite, and `migrate` adds Django's `django_session` table. A local-memory cache is added for the login count.
- Rule checked: plan T-22 grants the database-backed sessions, and §6 in `standards.md` names the cache. So the code is authorized. But `schema.md` §3 still says "Backend (database or signed cookie) is UNSPECIFIED", and `schema.md` lists no session table. The build record and the code disagree. The plan does not let Step 3 change `schema.md`. Only T-39 may change it.
- Why it matters: `schema.md` is meant to list every table the system has. It now leaves out a table that holds live login sessions.
- Recommendation: the architect decides where this gets recorded. One option is to fold it into T-39's `schema.md` change. Another is to log it as a known gap until then.

### F-5 — unstandardized_pattern — flag

- Status: Open
- Location: `csflite/settings.py` HTTPS block (`SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT` and the rest); plan tasks T-23 and T-25; `tests/web/test_login.py` module docstring.
- Decision: `SECURE_PROXY_SSL_HEADER` belongs to T-25. It was added during T-23 because the CSRF origin check needs to see HTTPS. The locked T-23 tests send HTTPS requests and say they "hold once the HTTPS redirect exists (T-25)". So T-23's check depends on T-25 work.
- Rule checked: AGENTS.md, IMPLEMENT stage: "Work through the tasks in order." T-21 in the plan says the login and logout tests "hold once the redirect exists". So the approved plan already expected this dependency, and the reordering follows from it. No rule says what to do when a task's check depends on a later task.
- Why it matters: when T-23 is marked done, its check also proves part of T-25. The task boundaries in the record then no longer match the work.
- Recommendation: the architect accepts the reordering, or records it in the Step 3 report. No code change is needed.

### F-6 — missing_required_element — flag

- Status: Open
- Location: plan Step 3 demo, first bullet (`docker compose run --rm web python manage.py migrate`); `docker-compose.yml` service `csflite` and its comment.
- Decision: the code names the service `csflite`. The approved plan's demo names it `web`.
- Rule checked: no rule covers demo wording. The reviewer instructions say to report any place where a record and the code disagree. P-2 in `harness/rules.md` forbids editing the approved plan, apart from its status column.
- Why it matters: an operator or reviewer who copies the demo command gets "no such service".
- Recommendation: the architect notes the correct command (`docker compose run --rm csflite python manage.py migrate`) in the Step 3 report or the pull request. A plan change would need an amendment.

## What was checked

- INV-14 (b) and (c), `standards.md`: passes. `settings.py` raises `ImproperlyConfigured` when public mode has no password (blank or spaces count as unset), and when a non-loopback host is set without public mode. `tests/web/test_guards.py` and the smoke script run each guard in a fresh process.
- INV-15: passes. The port is still published on `127.0.0.1` only. `ALLOWED_HOSTS` defaults to `localhost` and `127.0.0.1`. `CSFLITE_ALLOWED_HOSTS` is now passed into the container.
- INV-17 with the G-10 amendment: passes. Middleware sends every path except `/login` and `/healthz` to `/login` in public mode, unknown paths included. It runs after `SessionMiddleware` and before URL routing. Tests cover `/`, a planned route, an unknown path, a POST, and `/logout` with no session.
- INV-18 and §4 (no secret values in logs): passes. The password comes only from the environment, and the compose file passes `${CSFLITE_PASSWORD:-}` with no value. The failure log line is a fixed string. Canary-password tests cover captured logs, the guard errors and the container logs.
- INV-19: passes. `CsrfViewMiddleware` stays on, and no view is exempt. Tests check that a POST without a token is refused, on login and on logout.
- INV-20: passes. Debug with public mode refuses to start. Debug in local mode still starts.
- INV-23: passes. Django's SQLite backend turns foreign keys on, and `test_sqlite_foreign_keys_are_on` checks it.
- INV-25: passes. No `call_command("migrate")` in `csflite/`. The Dockerfile `CMD` and the compose file do not run `migrate`. A boot test checks that no table is created. The compose comment documents the separate command.
- INV-26: passes for the parts this change touches. The container is still non-root, and the health check still sends a `Host` from `CSFLITE_ALLOWED_HOSTS`. `/healthz` is exempt from the login and the HTTPS redirect, and it does not touch the database. `/data` is created owned by uid 10001 (see F-1 for the bind mount).
- INV-30: passes. All HTTPS settings sit inside `if CSFLITE_PUBLIC`. The redirect exempts exactly `^healthz$`. HSTS is 31536000 seconds, without `includeSubDomains` or `preload`. Session and CSRF cookies are `Secure`. `SECURE_PROXY_SSL_HEADER` trusts `X-Forwarded-Proto: https`. Local-mode tests show no redirect and no HSTS.
- INV-31: passes. The password is read at startup and kept in settings memory. It is compared with `constant_time_compare`, which a spy test confirms. `cycle_key()` starts a new session ID on sign-in, and the CSRF token is rotated.
- INV-32: passes. The session cookie is `HttpOnly` and `SameSite=Lax`. `SESSION_COOKIE_AGE` is 43200 seconds (12 hours). The end time is fixed with `set_expiry(datetime)`, so activity cannot extend it. `SESSION_SAVE_EVERY_REQUEST` is False. Sessions are database-backed and survive a restart (smoke step 3). The CSRF cookie keeps Django's defaults plus `Secure`.
- F-5, `standards.md` §3: passes. Every guard fails closed with an error that names the variable.
- F-12: passes. A wrong, blank or missing password returns the form again with status 200 and "Wrong password.". No session is created, and "login failed" is logged without the typed value.
- §6, `/login` limit: passes, except the reading noted in F-3.
- CO-1: the mount conforms (see F-1). `var/` is in `.gitignore`.
- CO-20: the three new variables are in `.env.example`. The caller reports `test_env_example.py` passes. I did not run it.
- Design §9: passes. SQLite is at the fixed path `/data/csflite.db`, and no variable moves it (tested). The `CSFLITE_PUBLIC` and `CSFLITE_ALLOWED_HOSTS` defaults match.
- Design §10: passes. Local mode has no login. Public mode has one password, a session and HTTPS rules.
- Design §11: passes, except F-1.
- Design §12: passes. Migrations are a separate command.
- Design §13: passes. `/login` and `/logout` are public mode only and 404 in local mode. `/logout` is POST only (405 on GET), protected by CSRF, ends the session and redirects to `/login`. This matches ADR-0013.
- `standards-gaps.md`: no open gap is treated as settled. G-10, G-13, G-14 and G-25 are resolved and followed. G-17 (no error-page rule) is untouched; the 429 response is plain text, and no rule covers its content.
- `architecture.md` OI-2, OI-3, OI-4, OI-5: the code matches the resolutions. Only `schema.md` §3 disagrees (F-4).
- P-2, `harness/rules.md`: passes. The only plan change in the diff is the status column for T-21 and T-22, written by `mark-done.sh`.
- P-1: T-23 to T-28 are not marked done. T-23 and T-24 cannot pass until F-2 is decided.
- INV-24 (Bandit): not confirmed. I could not run commands. `tests/container/smoke.py` calls `DATA_DIR.chmod(0o777)` with `# noqa: S103`. Ruff honours `noqa`, but Bandit does not. Bandit's world-writable check is HIGH severity, and CI does not exclude `tests/`. A person should confirm that `bandit -r . ... --severity-level high` is clean before the pull request.
- Not judged: code quality, style and performance, which are outside this reviewer's remit.
