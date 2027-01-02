---
reviewed: branch feat/phase4-web-interface, plan phase4-web-interface Step 4 (T-29 to T-38), read from the working tree
reviewer: architecture
verdict: findings
findings_count: 7
date: 2026-12-28
review_file: docs/specs/checks/CHK-0013-phase4-step4-review.md
---

# Review: Phase 4 Step 4, mock UX and lookup loading

Verdict: findings. The most important one is that in public mode `/static/` is served without a signed-in session, but INV-17 lists only `/login` and `/healthz` as exempt routes.

Note on method: this reviewer had no shell, so it could not run `git diff origin/master...HEAD` or `git log`. It read the files the caller named in the working tree and compared them with the plan, `standards.md`, `standards-gaps.md`, `architecture.md` and the design. It did not check the approval hash or the plan's status column against `mark-done.sh` output.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | invariant_violation | block | Fixed | WhiteNoise runs before the login middleware, so `/static/` answers in public mode with no session. INV-17 exempts only `/login` and `/healthz` |
| F-2 | standard_violation | flag | Fixed | F-9 defines "invalid" as failing the checks INV-10 names. The startup check skips two of them: the template ID match and the CSWP 29 ID list |
| F-3 | unstandardized_pattern | flag | Accepted | The lookup checks now exist twice, in `lookup.py` and in `tests/test_csf_lookup_data.py`. No rule says which copy is authoritative |
| F-4 | unstandardized_pattern | flag | Fixed | Static files are served through `WHITENOISE_USE_FINDERS=True`, with no `collectstatic` step and no `STATIC_ROOT`. No record says how static files reach the image |
| F-5 | unstandardized_pattern | flag | Fixed | Compose passes `CSFLITE_CSF_LOOKUP`, and `.env.example` tells operators to put a lookup file in `./var`. This conflicts with design §12 and arch TB-7, and no step 4 task asks for the compose change |
| F-6 | unstandardized_pattern | flag | Accepted | The default lookup path is worked out from `BASE_DIR`, not set to the design §9 value `/app/data/csf_lookup.csv`. G-26 says the design defaults stay |
| F-7 | unstandardized_pattern | flag | Accepted | The templates keep inline `style` attributes and a `<style>` block. No rule covers a Content Security Policy, so this choice becomes a precedent |

## Findings

### F-1 — invariant_violation — block

- Status: Fixed
- Location: `csflite/settings.py` lines 60-68 (`MIDDLEWARE`). `csflite/assessments/login.py` line 12 (`EXEMPT_PATHS`).
- Decision: `whitenoise.middleware.WhiteNoiseMiddleware` sits before `PublicModeLoginMiddleware`. WhiteNoise answers `/static/...` itself and never passes the request on, so the login middleware never sees it. In public mode, `/static/assessments/styles.css` returns 200 with no session.
- Rule checked: INV-17 in `docs/specs/standards.md` says every page MUST require a signed-in session. It says "`/login` is the only route exempt", and the amendment adds `/healthz`. The text lists no other exemption. `/static/` is a third route that answers without a session. The middleware docstring says an unknown path "reveals nothing", but a static path now shows whether a file exists. No test or smoke check covers `/static/` in public mode. SecurityMiddleware still runs first, so plain HTTP to `/static/` is still sent to HTTPS, and INV-30 holds.
- Why it matters: INV-17 is a MUST invariant with a closed list of exemptions. Today the only static file is a copied, non-sensitive stylesheet. But with this order, anything later placed under an app's `static/` folder is public too. The `/login` page extends `base.html` and loads the stylesheet, so it needs the stylesheet to be reachable without a session.
- Recommendation: the architect decides between two options. (a) Amend INV-17 to exempt `/static/`, marked approved-not-derived with its reason, and add a no-session test. (b) Move WhiteNoise after the login middleware and accept an unstyled `/login` page, or exempt the stylesheet alone.
- Resolution: Fixed in commit 44f7480. Architect decision, 2026-12-29.

### F-2 — standard_violation — flag

- Status: Fixed
- Location: `csflite/assessments/lookup.py` `_problems()` and `load()`. `csflite/assessments/apps.py` `ready()`.
- Decision: the startup check covers the header, the row count, empty cells, the ID pattern, the function prefix, duplicate IDs and weights. It does not check that the IDs match `templates/governance_checks_template.csv` (`test_lookup_ids_match_the_checklist_template`). It does not check that every ID is in the CSWP 29 list (`test_lookup_ids_exist_in_cswp29`, INV-27). The image does not ship `templates/` or `tests/fixtures/`, so the check could not run those two at startup as things stand.
- Rule checked: F-9 in `standards.md` says "Invalid means it fails the checks INV-10 names". INV-10 names `tests/test_csf_lookup_data.py`, and that file holds both of these checks. So an operator could point `CSFLITE_CSF_LOOKUP` at a file whose IDs are well formed but not real, and the app would start. Separately, the check runs in `AppConfig.ready()`, so a bad file also stops `manage.py migrate` and every other management command. F-9 says only that "the app does not start". It is silent on release commands. INV-25 holds: `ready()` never calls `migrate`.
- Why it matters: the record promises a startup check that the code does not deliver. Once the lookup is a setting the operator controls (G-26), the shipped test suite no longer covers the file actually loaded.
- Recommendation: the architect decides whether F-9 should be narrowed to the checks that can run at startup, or whether the startup check should gain the ID-list and template checks. Also decide whether a bad file should block management commands.
- Resolution: Fixed in commit 44f7480. Architect decision, 2026-12-29.

### F-3 — unstandardized_pattern — flag

- Status: Accepted
- Location: `csflite/assessments/lookup.py` lines 22-86. `tests/test_csf_lookup_data.py` lines 21-96.
- Decision: `COLUMNS`, `ROW_COUNT`, `ID_PATTERN`, `FUNCTION_BY_PREFIX` and the `_problems` logic are copied, not shared. The `lookup.py` docstring says its checks "are the ones `tests/test_csf_lookup_data.py` runs".
- Rule checked: no rule covers this. CO-7 and ADR-0004 say where the data lives, not where its validation lives. No test asserts that the two copies agree. `tests/web/test_lookup.py` runs four corruptions against `lookup.load`. The test file's own validator is checked against nine.
- Why it matters: if one copy changes and the other does not, the startup check and the test suite disagree about what a valid file is. F-9 depends on the two agreeing.
- Recommendation: decide which copy is authoritative. For example, the test could call `lookup._problems`, or a test could assert that both copies reject the same set of corruptions. Record the choice.
- Resolution: Accepted with no change. Architect decision, 2026-12-29 (commit 44f7480).

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/settings.py` lines 123-127.
- Decision: `WHITENOISE_USE_FINDERS = True`, with no `STATIC_ROOT` and no `collectstatic` in the Dockerfile. WhiteNoise finds the files through Django's static finders when the app starts.
- Rule checked: no rule covers this. `architecture.md` §3 lists "Static files | WhiteNoise | 6.12.0" and design §7 gives the reason for WhiteNoise, but neither says how files are collected or served. INV-11 passes: the finders search only app `static/` folders, and evidence is under `/data/evidence`, outside them. CO-12 passes: 6.12.0 is exact in `pyproject.toml` and `poetry.lock`.
- Why it matters: this is a build and runtime choice. Leaving out the collect step is a build-step decision. Serving through finders is the mode WhiteNoise documents mainly for development. Left unrecorded, it becomes the precedent for every later static file.
- Recommendation: the architect accepts it and records it, in `architecture.md` §3 or a standards row, or asks for a `collectstatic` step in the image build stage.
- Resolution: Fixed in commit 44f7480. Architect decision, 2026-12-29.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docker-compose.yml` line 21. `.env.example` lines 26-30. `tests/container/smoke.py` lines 328-347.
- Decision: compose now forwards `CSFLITE_CSF_LOOKUP`. `.env.example` tells the operator that a file in `./var` can be used as `/data/csf_lookup.csv`, and the smoke script runs the app on `/data/other.csv`.
- Rule checked: design §12 says the local profile "does not bind-mount" the lookup, "so reweighting a subcategory means rebuilding the image. This keeps `lookup_digest` (§8) tied to a file that shipped with a known image". `architecture.md` TB-7 says "Loaded once at boot from the image", and §5 says the reference data is "`csf_lookup.csv` in the image". G-26 (`standards-gaps.md`) keeps `CSFLITE_CSF_LOOKUP` as an operator setting. It does not say compose forwards it, and it does not reconcile design §12 or TB-7. No step 4 task names a compose change. T-32 adds the variable to `.env.example` only, and T-26 ("pass the new variables") was step 3. AGENTS.md says "Never build anything the scope does not ask for." Without the compose line, the variable listed in `.env.example` would not reach the container, so CO-20's list would be misleading. That explains the change but does not authorize it.
- Why it matters: the local profile can now load reference data from the organization-data mount. That weakens what `lookup_digest` is meant to prove, against two records that still say the opposite.
- Recommendation: the architect decides whether forwarding is in scope. If yes, amend design §12 and TB-7 (outside this plan's file list, so it needs a plan amendment or a later task). If no, drop the compose line and the `./var` advice.
- Resolution: Fixed in commit 44f7480. Architect decision, 2026-12-29.

### F-6 — unstandardized_pattern — flag

- Status: Accepted
- Location: `csflite/settings.py` line 52. `tests/web/test_lookup.py` `test_the_path_defaults_to_the_shipped_file`.
- Decision: when `CSFLITE_CSF_LOOKUP` is unset or empty, the default is `BASE_DIR / "data" / "csf_lookup.csv"`. In the image, `BASE_DIR` is `/app`, so it resolves to `/app/data/csf_lookup.csv`. Outside the image it resolves to the repo's `data/`. The test pins the repo path.
- Rule checked: design §9 gives the default as `/app/data/csf_lookup.csv`. G-26 says "The design §9 paths stay the defaults". The code matches the record only inside the image, and no record says the default is relative.
- Why it matters: a later reader, or the `CSFLITE_MEDIA_ROOT` work in T-64, may copy either form. The record and the code should say the same thing.
- Recommendation: decide whether design §9 should say "the shipped `data/csf_lookup.csv`, which is `/app/data/csf_lookup.csv` in the image", or whether the code should use the fixed path.
- Resolution: Accepted with no change. Architect decision, 2026-12-29 (commit 44f7480).

### F-7 — unstandardized_pattern — flag

- Status: Accepted
- Location: `csflite/assessments/templates/assessments/*.html` (the `<style>` block in `base.html`, inline `style` attributes throughout). `views.py` `SEVERITIES`, which puts CSS text into a `style` attribute.
- Decision: the templates keep the prototype's inline styles. Plan decisions 12 and 24 require the prototype's layout. They do not say how it is delivered.
- Rule checked: no rule covers this. `standards.md` has no Content Security Policy (CSP) rule. A CSP is a response header that tells the browser which scripts and styles it may run. CO-16 passes: no `<script>` tag, no React runtime, no `package.json`. CHK-0010 F-6 passes: `styles.css` has no Google Fonts `@import`, and the font stacks fall back to `system-ui`. INV-29 passes: no page claims compliance.
- Why it matters: a future CSP would need `style-src 'unsafe-inline'`, or the templates would need rewriting. The choice is being made by default across every screen.
- Recommendation: the architect accepts inline styles for the mock and the screens that replace it, or opens a gap for a CSP rule before step 5 builds on these templates.
- Resolution: Accepted with no change. Architect decision, 2026-12-29 (commit 44f7480).

## What was checked

- Instructions and records read: `harness/reviewers/architecture.reviewer.md`, `AGENTS.md`, the approved plan (decisions 12, 23, 24, the mock pieces, T-29 to T-38, "Files this plan changes outside code"), the check script cases T-29 to T-38, `docs/specs/standards.md` (all sections), `docs/specs/standards-gaps.md`, `docs/specs/architecture.md` (§3 static row, TB-5, TB-7, §5), design §7, §8, §9, §12 and §13, `docs/specs/checks/README.md`, CHK-0010 and CHK-0012 finding lists. `standards.md` has no section titled "Review checklist", so no checklist was run.
- G-18 and F-9 recording (T-29): G-18 is RESOLVED 2026-12-28. F-9 is fail-closed, names the path and the setting, and is marked approved-not-derived. INV-10's evidence points to F-9. The §7 counts are consistent: 7 of 12 failure modes defined, 2 UNSPECIFIED. Passed, apart from F-2.
- G-26 recording: a new row, RESOLVED 2026-12-28, affecting CO-7, CO-20 and F-9. Gap coverage counts are updated (16 silent, G-18 and G-26 resolved). Passed, apart from F-5 and F-6.
- Docs changed against the plan's file list: only `standards.md` and `standards-gaps.md`, both listed for T-29. Passed, as far as the working tree shows.
- CO-7: the lookup is loaded once in `AppConfig.ready()` and held in memory as read-only `MappingProxyType` rows. No model exists, and `test_no_model_holds_reference_data` guards this. Passed.
- F-9 error text: names the path and `CSFLITE_CSF_LOOKUP`, and contains no secret. Tested in `tests/web/test_lookup.py` and in the smoke script step 4. Passed.
- INV-25: `ready()` does not call `migrate`. The smoke script runs `migrate` as a separate `compose run` before the public-mode sign-in. That matches INV-25 and the design §12 release command. Passed.
- INV-14 and F-5: guards unchanged. Passed.
- INV-17 for the mock screens: the smoke script checks every mock route in public mode, with and without a session. Passed for pages. `/static/` is not covered: F-1.
- INV-30: SecurityMiddleware runs before WhiteNoise, so the HTTPS redirect and HSTS also apply to static files. Passed.
- INV-11: WhiteNoise serves only finder locations, and evidence is not among them. Passed.
- INV-19: no new POST routes. The mock forms have no POST, which the T-36 check and the smoke script both confirm. Passed.
- CO-3: the mock computes no figure. Results shows `MOCK_RESULTS` ("—") only. Passed.
- CO-12: `whitenoise = "6.12.0"` is exact, and `poetry.lock` holds 6.12.0. Passed.
- CO-16: no script tags, no React, no `support.js` or `_ds_bundle.js`. Passed.
- CO-20: `CSFLITE_CSF_LOOKUP` is in `.env.example`. Passed.
- CO-2 and CO-10: code is in `csflite/assessments/`, and the test is in `tests/web/test_lookup.py`. Passed.
- T-34 and decision 24: `mock.py` holds the four pieces, no `MOCK_QUESTIONS`, and no subcategory ID. Questions come from the lookup, including ID.AM-01. Passed.
- Design §13 route shapes: `/assessments/new`, `/assessments/<id>/section/<n>`, `/assessments/<id>/results`. Section 7 returns 404. Passed.
- §4 logging: the mock views log nothing, and the lookup error carries reference data only, which is not sensitive. Passed.
- INV-29: no compliance claim in the templates. Passed.
- Not verified: the git diff and log, the approval hash, and whether each status change came from `mark-done.sh`.
