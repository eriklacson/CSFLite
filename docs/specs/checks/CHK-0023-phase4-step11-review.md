---
reviewed: branch feat/phase4-web-interface, diff origin/master...HEAD (Step 11, tasks T-76 to T-80)
reviewer: architecture
verdict: findings
findings_count: 4
date: 2027-01-02
review_file: docs/specs/checks/CHK-0023-phase4-step11-review.md
---

# Review: Phase 4 Step 11, error page, CI rule checks and end-to-end run

The verdict is findings: I found no broken invariant, and the main finding (F-1) is that the install status counts in `standards.md` section 7 do not match the rows.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | standard_violation | flag | Fixed | Section 7 says 11 rows are installed only in part, but the rows do not say that. INV-17 still says "routes built so far" |
| F-2 | unstandardized_pattern | flag | Accepted | Error tracebacks now go to the logs by design, and nothing says what they may hold |
| F-3 | unstandardized_pattern | flag | Fixed | The section 4 row on error detail still says "Other error detail is not stated" |
| F-4 | unstandardized_pattern | flag | Fixed | The CI row in `architecture.md` does not list the new code rule checks step |

## Findings

### F-1 — standard_violation — flag

- Status: Fixed
- Location: `docs/specs/standards.md` section 7, "Install status: installed" row (line 224). INV-17 row (line 112).
- Decision: The change rewrites the count line. It says 11 rows are installed only in part: CO-1, CO-5, CO-12, INV-1, INV-2, INV-17, INV-18, INV-26, INV-33, INV-35 and INV-36.
- Rule checked: `standards.md` section 7: "Install status is updated at the end of each step, for every row." The rows do not back the line.
  - CO-1, CO-12, INV-18 and INV-26 say "in part".
  - INV-17 says "installed (routes built so far)". Its evidence says "Each later step adds its routes". The import was the last new route, in step 10.
  - CO-5, INV-1, INV-2, INV-33, INV-35 and INV-36 say plain "installed".
- Why it matters: A reader cannot tell which controls are still incomplete.
- Recommendation: Check each of the 11 rows. Then correct either the row or the count. Decide whether INV-17 is now fully installed.
- Resolution: Fixed in commit 749f8f7. Architect decision, 2027-01-02.

### F-2 — unstandardized_pattern — flag

- Status: Accepted
- Location: `docs/specs/standards.md` F-4 row (line 155) and "PII in logs" row (line 178). `tests/web/test_errors.py`.
- Decision: F-4 now says the traceback goes to stdout. A traceback is the program's record of where an error happened. It includes the error's own message, which can repeat the data being handled.
- Rule checked: `standards.md` section 4 says logs MUST NOT contain response values, notes, labels, organization names or original filenames. It says marker tests check this, and "Later flows add theirs".
  - `test_errors.py` checks the response body only. It does not check the logs.
  - The end-to-end run checks the logs after a forced error. That error is on `GET /`, which sends no user data.
  - I found no actual leak. No rule says how error messages in tracebacks are kept clean.
- Why it matters: An error raised while saving an answer or a file could write confidential text to the logs. No test would show it.
- Recommendation: Decide between two options. Accept the risk and write it in section 4. Or require a marker test that forces an error while user data is being saved.
- Resolution: The log risk is accepted and written in `standards.md` section 4. Architect decision, 2027-01-02 (commit 749f8f7).

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md` section 4, "Error detail returned to client" row (line 175).
- Decision: The row still says "Other error detail is not stated".
- Rule checked: No rule ID covers this. The same change adds F-2 and F-4, which state that a server error shows "No stack trace and no other detail".
- Why it matters: Two parts of one record now disagree about whether error detail is decided.
- Recommendation: Update the row to point to F-2 and F-4. Say what is still undecided, if anything.
- Resolution: Fixed in commit 749f8f7. Architect decision, 2027-01-02.

### F-4 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/architecture.md` section 3, CI row (line 64). `.github/workflows/python-lint.yaml`, step "Code rule checks".
- Decision: The change adds a CI step that runs `tests/ci/check_rules.py all`.
- Rule checked: No rule ID covers this. The CI row lists what CI runs: Black, Ruff, Bandit, pytest, the container smoke check and two scans. It does not list the new step. `AGENTS.md` and `standards.md` do. The plan does not let step 11 edit `architecture.md`.
- Why it matters: The architecture record no longer gives the full list of CI checks.
- Recommendation: Allow a one-line edit to the CI row and record it as an override, or add it to a later docs task.
- Resolution: Fixed in commit 749f8f7. Architect decision, 2027-01-02.

## What was checked

I read the diff, the changed files and the records. I could only read and search. I ran no tests, Ruff, `check_rules.py`, smoke step or task check. I did not confirm that the T-77 tests failed before T-78. `standards.md` has no section titled "Review checklist".

Passed, by reading:

- G-17, F-2 and F-4: the gap is marked RESOLVED, and both rows are specified. `500.html` holds the two fixed lines the F-4 row quotes. It uses no request data.
- F-2: `test_errors.py` covers a view crash, a lost database, a failed session check in public mode, and `/healthz` with the database down.
- "Traceback goes to stdout": the `django` logger in `settings.py` writes to stdout.
- INV-17 and INV-19: no route, middleware or login exemption changed.
- INV-24: the new CI step adds to Black, Ruff, Bandit and pytest. It removes none.
- INV-26: the Dockerfile did not change. The end-to-end run checks the non-root user and stdout logs.
- CO-2: the new template is inside the app.
- CO-3, CO-4, CO-6 and INV-9: no scoring or export code changed. The end-to-end run compares both exports with the golden files.
- CO-8: the app reads only `CSFLITE_` names, `PORT` and `DJANGO_SETTINGS_MODULE`, which is Django's own.
- CO-10: `tests/web/test_errors.py` is in the right folder and repeats no file name.
- CO-11 and `AGENTS.md`: both name `TID251`, and `pyproject.toml` matches. The pre-commit Ruff hook reads the same settings.
- CO-12 and INV-28: no dependency was added.
- CO-14, CO-16, CO-17, CO-18, CO-19: each has the mechanism its row names.
- CO-20: no new environment variable.
- INV-29: the scan covers the paths its row lists. I saw no claim in `csflite/`, `tools/` or the golden files.
- Standards section 7: the totals for named mechanisms (19 and 36), installed rows (55) and failure modes (10 of 12) are consistent. The "in part" figure is F-1.
- Docs list: `standards.md`, `standards-gaps.md` and `AGENTS.md` are allowed for T-76 or T-79. The plan diff changes only the status column of T-76 to T-80.

Noted, not findings:

- `500.html` sits in `templates/`, not `templates/assessments/` as plan decision 6 describes. Django's default error handler looks for it under that name.
- The `env-prefix` check skips any variable read through a Python variable called `name`, anywhere in the scanned code. It is meant for `_flag(name)` only.
- The compliance-claim pattern catches "compliant", "certified" and "compliance achieved, confirmed or verified". It would miss "in compliance with" or "complies with". It does not scan the root `templates/` folder or `README.md`. INV-29 is marked PARTIAL.
- CO-8 and CO-18 are still marked locus `[G]`, although a pipeline check (`[P]`) now enforces them.
- The end-to-end run is not in CI, which runs smoke steps 2 and 3 only. No rule or task requires it there.
- Scope SC-1 names a browser test in `tests/web/`. T-80 is a standard-library script in `tests/container/`. The approved plan chose this, and CHK-0010 saw it as an open item.
- The date in the `standards-gaps.md` front matter is still 2026-12-30.
