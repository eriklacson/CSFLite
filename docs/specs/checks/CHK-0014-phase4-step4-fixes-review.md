---
reviewed: fixes after CHK-0013 for plan phase4-web-interface Step 4, read from the working tree (docs/specs/standards.md INV-17 and F-9; docs/specs/phase-4/phase-4-web-interface.md §12; docs/specs/architecture.md §3 Static files, TB-7, §5 Reference data; Dockerfile; .dockerignore; .gitignore; csflite/settings.py; csflite/settings_test.py; csflite/assessments/login.py; tests/web/test_static.py; tests/container/smoke.py step_4)
reviewer: architecture
verdict: findings
findings_count: 4
date: 2026-12-29
review_file: docs/specs/checks/CHK-0014-phase4-step4-fixes-review.md
---

# Review: Phase 4 Step 4 fixes after CHK-0013

Verdict: findings. The CHK-0013 block finding (F-1) is closed, and the fixes match the architect's decisions. Four findings remain, all `flag`. The most important is that INV-27 and INV-10 do not say whether they cover a lookup file the operator supplies, and with the narrowed F-9 nothing checks that file's IDs against CSWP 29.

Note on method: this reviewer had no shell. It read the named files in the working tree. It did not run the tests, the smoke script or an image build, and it did not see a git diff.

## Status of the CHK-0013 findings

| CHK-0013 | Architect decision | Now |
|---|---|---|
| F-1 | Exempt `/static/` in INV-17, add a test | Closed. INV-17 has a dated amendment that names CHK-0013 F-1 and its reason, and it keeps INV-11 (no evidence). `tests/web/test_static.py` checks three things in public mode: the stylesheet returns 200 with no session, a page still redirects to `/login`, and a missing static file still redirects to `/login`. Smoke step 4 checks the stylesheet in public mode with no session, against the real image. SecurityMiddleware still runs before WhiteNoise, so INV-30 holds. The `login.py` comment explains why `/static/` is not in `EXEMPT_PATHS` |
| F-2 | The template and CSWP 29 checks run in the test suite, not at startup | Closed in part. F-9 now lists the startup checks and says the other two run in the test suite. TB-7 agrees. Two things are left open: the `lookup.py` docstring (new F-2 below), and the part of CHK-0013 F-2 about management commands, which no decision covers (new F-4) |
| F-3 | The duplicate validator is fine | Accepted. Nothing to check. The architect sets the status |
| F-4 | Add `collectstatic` to the image | Closed. The Dockerfile runs `collectstatic --noinput` in the runtime stage, before `USER csflite`. `STATIC_ROOT` is `/app/staticfiles`. Finder mode is limited to `settings_test.py`. `architecture.md` §3 and design §12 both record the step. `staticfiles/` is in `.dockerignore` and `.gitignore` |
| F-5 | Design §12 lets the operator point `CSFLITE_CSF_LOOKUP` at another file. TB-7 to match | Closed for §12, TB-7 and arch §5. Design §8 and §9 still say the old thing (new F-1) |
| F-6 | Accepted | The settings comment now gives the image default `/app/data/csf_lookup.csv`. The architect sets the status |
| F-7 | Accepted | Nothing to check. The architect sets the status |

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | missing_required_element | flag | Fixed | Design §8 and the §9 `CSFLITE_CSF_LOOKUP` row still say the lookup always ships in the image and an edit needs an image rebuild. That conflicts with the new §12 and TB-7 |
| F-2 | missing_required_element | flag | Fixed | The `lookup.py` docstring still says its checks are the ones `tests/test_csf_lookup_data.py` runs. Under the narrowed F-9 that is no longer true |
| F-3 | unstandardized_pattern | flag | Fixed | INV-27 and INV-10 are scoped to `data/csf_lookup.csv`. No record says whether they apply to a file the operator supplies. Under the narrowed F-9, nothing checks that file's IDs against CSWP 29 or the template |
| F-4 | unstandardized_pattern | flag | Fixed | Because the lookup check runs in `AppConfig.ready()`, a bad file stops `migrate`, every other management command and now the image build's `collectstatic`. F-9 says only "the app does not start". CHK-0013 F-2 asked about this and no decision covers it |

## Findings

### F-1 — missing_required_element — flag

- Status: Fixed
- Location: `docs/specs/phase-4/phase-4-web-interface.md` §8, line 142 ("Because the file ships in the image (§12) and is read at boot, the edit takes effect on the next image build and restart"). §9 table, line 200, `CSFLITE_CSF_LOOKUP` row ("The image ships this file (§12). `lookup_digest` (§8) is computed over its bytes").
- Decision: §12 now says the operator can point `CSFLITE_CSF_LOOKUP` at a file in `./var`, and that `lookup_digest` then records that file. §8 and §9 were not changed.
- Rule checked: the core rule in `harness/reviewers/architecture.reviewer.md`, under which a record must not contradict another record or the code. TB-7 and §12 were amended under the architect's F-5 decision. §8 and §9 still say the opposite. CHK-0011 F-9 sets the precedent of reporting stale record text as `missing_required_element`.
- Why it matters: a reader of §8 or §9 would conclude that the reference data cannot change without a rebuild, and that `lookup_digest` always covers the shipped file.
- Recommendation: the architect decides whether §8 and the §9 row get the same wording as §12, for example "by default". The plan lists the design file only for T-1, so the architect should say which task or decision covers the edit, as was done for the §12 change.
- Resolution: Fixed in commit 64c166a. Architect decision, 2026-12-29.

### F-2 — missing_required_element — flag

- Status: Fixed
- Location: `csflite/assessments/lookup.py` line 7: "The checks are the ones `tests/test_csf_lookup_data.py` runs on the shipped file (INV-10)."
- Decision: the docstring was not changed when F-9 was narrowed.
- Rule checked: F-9 in `docs/specs/standards.md`, as amended 2026-12-29, says the template ID match and the CSWP 29 ID list run in the test suite, not at boot. The code comment says the startup check runs the same checks as the test file. The record and the code disagree. This reviewer does not decide which is right.
- Why it matters: this is the sentence that led CHK-0013 F-2 to treat the two as the same set. Left as it is, it misstates what an operator file is checked against.
- Recommendation: make the docstring match F-9, for example "a subset of the checks", and name the two it leaves out.
- Resolution: Fixed in commit 64c166a. Architect decision, 2026-12-29.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md` INV-10 and INV-27 (Scope column: `data/csf_lookup.csv`). F-9 as narrowed. Design §12, line 305.
- Decision: together, the F-2 and F-5 decisions mean an operator can load a lookup file that has never passed the CSWP 29 ID check or the template ID match. A well-formed but invalid ID, such as `ID.AM-99`, would load and be scored.
- Rule checked: INV-27 says "Every `csf_subcategory_id` in reference data MUST be validated against NIST CSWP 29 before it is added". Its scope is the shipped file only. INV-10 is scoped the same way. No row says whether an operator-supplied file counts as "reference data", or whose job it is to check it. G-26 makes the path a setting but does not address validation. This is not reported as an invariant violation, because the scope column as written excludes the operator file.
- Why it matters: INV-27 protects the claim that CSFLite scores real CSF 2.0 subcategories. That claim now holds only for the default file, and no record says so.
- Recommendation: the architect decides whether this is intended. If it is, state in INV-27 and INV-10 (or F-9) that they cover the shipped file only and that an operator file is the operator's responsibility. If it is not, the startup check needs the CSWP 29 list, which the image does not ship today.
- Resolution: Fixed in commit 64c166a. Architect decision, 2026-12-29.

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `csflite/assessments/apps.py` `ready()` (`lookup.load_at_startup()`). `Dockerfile` lines 46-47 (`collectstatic`). `docs/specs/standards.md` F-9.
- Decision: the lookup check runs whenever Django loads its apps. That includes `manage.py migrate`, the INV-25 release command and, since the F-4 fix, the `collectstatic` step in the image build. A bad shipped file now fails the image build. A bad operator file blocks migrations.
- Rule checked: F-9 says only "The app does not start". It does not mention release commands or the build. CHK-0013 F-2 asked the architect to decide whether a bad file should block management commands. The decision as relayed covers only where the template and CSWP 29 checks run. INV-25 holds: `ready()` does not call `migrate`.
- Why it matters: the build behaviour is new with this change and is not recorded. Failing the build on a bad shipped file may be what the architect wants, but it is now a precedent without a decision.
- Recommendation: the architect decides whether to accept this, and if so adds one sentence to F-9 saying that a bad file also stops management commands and the image build.
- Resolution: Fixed in commit 64c166a. Architect decision, 2026-12-29.

## What was checked

- Instructions and records read: `harness/reviewers/architecture.reviewer.md`, `AGENTS.md`, CHK-0013, `docs/specs/checks/README.md`, the approved plan (Amendments, "Files this plan changes outside code"), `standards.md` INV-10, INV-11, INV-17, INV-18, INV-25, INV-26, INV-27, INV-30 and F-9, `standards-gaps.md` G-26, `architecture.md` §3, TB-5, TB-7 and §5, and design §8, §9, §11 and §12. `standards.md` has no section titled "Review checklist", so no checklist was run.
- INV-17: the amendment is dated, names the architect and CHK-0013 F-1, gives a reason and keeps INV-11. A missing static file is not exempt, and a test shows it. Passed.
- INV-11 and TB-5: `STATIC_ROOT` is `/app/staticfiles`, and evidence lives under `/data`. No `STATICFILES_DIRS` points at data. Passed.
- INV-30: SecurityMiddleware runs before WhiteNoise, so the HTTPS redirect and HSTS also cover `/static/`. The tests use the HTTPS client. Passed.
- INV-18: the build key comes from `secrets.token_urlsafe` inside one `RUN` command. It is not set in `ENV`, not written to a file, and the image history holds only the command text. Passed.
- INV-26: multi-stage build kept. `collectstatic` runs in the runtime stage without Poetry, before `USER csflite`. The non-root user, the Gunicorn bind, `HEALTHCHECK` and stdout logs are unchanged. Design §12 now lists the step. Passed.
- INV-25: `ready()` does not call `migrate`. The smoke script still runs `migrate` as a separate command. Passed (see F-4 for build and command side effects).
- `settings_test.py`: `WHITENOISE_USE_FINDERS` is limited to tests, and the file stays out of the image through `.dockerignore`. The production path is covered by smoke step 4. Passed.
- `.dockerignore` and `.gitignore` both list `staticfiles/`. Passed.
- F-9 recording: fail-closed, names the path and the setting, approved-not-derived, and the narrowing is dated and names CHK-0013 F-2. Passed, apart from F-2, F-3 and F-4.
- TB-7 and arch §5: match design §12 and G-26, dated and citing CHK-0013 F-2 and F-5. Passed.
- Arch §3 Static files row: records the `collectstatic` step and cites design §12. Passed.
- Docs edits against the plan's file list: `standards.md`, `architecture.md` and the design file are all listed, so T-90's file-level check would pass. No step 4 task names these edits. They rest on the architect's 2026-12-29 decisions, cited inline, as the CHK-0011 amendments did. Not raised as a finding.
- G-26 is still RESOLVED and is not contradicted. Passed.
- Not verified: test and smoke results, an image build, the git diff, the approval hash and the plan's status column.
