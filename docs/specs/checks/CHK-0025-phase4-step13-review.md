---
reviewed: Step 13 (T-85 to T-90) of plan phase4-web-interface on feat/phase4-web-interface, read from the working tree files, not from the diff
reviewer: architecture
verdict: findings
findings_count: 9
date: 2027-01-02
review_file: docs/specs/checks/CHK-0025-phase4-step13-review.md
---

# Review: Step 13, the docs rewrite

The verdict is findings, none blocking; the main one is that `architecture.md` still says the web application is not built, and this review could not see the diff.

Limit of this review: `/tmp/step13.diff` did not exist, and I could not run git. I read the changed files as they are in the working tree. I could not confirm which lines this commit changed, so some findings may be about older text. I could not confirm which files the commit touched (T-90). I ran no tests, checks or containers.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Fixed | `architecture.md` says the Phase 4 web application is not built yet |
| F-2 | unstandardized_pattern | flag | Fixed | `AGENTS.md` says ADR-0009 and `schema.md` still describe tenant-ready tables, although G-1 is resolved |
| F-3 | unstandardized_pattern | flag | Fixed | `README.md` Technical Stack gives the data layer as CSV/JSON and omits Django, SQLite and Docker |
| F-4 | standard_violation | flag | Fixed | `CONTRIBUTING.md` branch names do not follow `BRANCHING.md` |
| F-5 | unstandardized_pattern | flag | Fixed | `CONTRIBUTING.md` omits the code rule checks and says to use the latest Poetry |
| F-6 | unstandardized_pattern | flag | Fixed | `GETTING_STARTED.md` has the reader save filled supplement answers inside the repo's `templates/` |
| F-7 | unstandardized_pattern | flag | Fixed | The brief states an import boundary that has no standards row |
| F-8 | unstandardized_pattern | flag | Fixed | `standards.md` uses `retired`, which is not in its install status words |
| F-9 | missing_required_element | flag | Fixed | T-85 to T-90 are still `todo`, and the amendment that unblocks them is not applied |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/architecture.md` line 12
- Decision: The mode note still reads "the Phase 4 web application, which is not built yet".
- Rule checked: No standards row covers this. The reviewer instructions require a finding where a record and the code disagree. `csflite/` exists, and `standards.md` and the brief both say it is built.
- Why it matters: `architecture.md` is a build record. A reader gets two opposite answers.
- Recommendation: Decide whether to correct the line now. The plan gives step 13 no `architecture.md` edit, so it needs a recorded override, as earlier steps did (`standards-gaps.md` §7).
- Resolution: `architecture.md` says the application is built and release approval is pending. Architect decision, 2027-01-02.

### F-2 — unstandardized_pattern — flag

- Status: Fixed
- Location: `AGENTS.md`, Architecture section, "Doc templates"
- Decision: The text says "ADR-0009 and `schema.md` still describe tenant-ready tables; see `docs/specs/standards-gaps.md` G-1."
- Rule checked: No standards row covers this. G-1 is marked RESOLVED. `standards.md` says those two records "used to" put tenancy in the Phase 4 tables. `schema.md` 0.2 describes tenant fields for the later multi-tenant release only. The sentence is carried over from the earlier `AGENTS.md`.
- Why it matters: An agent may think the conflict is still open.
- Recommendation: Say that G-1 is resolved and Phase 4 has no tenancy (INV-34), or remove the sentence.
- Resolution: The sentence in `AGENTS.md` now says Phase 4 tables carry no tenancy fields (INV-34). Architect decision, 2027-01-02.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `README.md`, "Technical Stack"
- Decision: The list reads "Data: CSV/JSON". It names no web framework, database or container.
- Rule checked: No standards row covers this. The code uses Django, a SQLite file at `/data/csflite.db` and a container (`csflite/settings.py`, `Dockerfile`). `architecture.md` §3 records the same.
- Why it matters: T-87 updates the README for the web app. This section still describes the CLI-era stack.
- Recommendation: Update the list, or point to `architecture.md` §3.
- Resolution: `README.md` lists Django, SQLite and Docker. Architect decision, 2027-01-02.

### F-4 — standard_violation — flag

- Status: Fixed
- Location: `docs/CONTRIBUTING.md`, "Pull Request Process", item 1
- Decision: The examples include `docs/fix-getting-started-links`.
- Rule checked: `BRANCHING.md` requires `<type>/<stub>`, with the types `feat`, `doc`, `fix`, `harness` and `refactor`. `docs` is not a type.
- Why it matters: A contributor who follows the guide breaks the branch rule.
- Recommendation: Use `doc/...`, or link to `BRANCHING.md`.
- Resolution: `CONTRIBUTING.md` points to `BRANCHING.md` and uses `doc/`. Architect decision, 2027-01-02.

### F-5 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/CONTRIBUTING.md`, "Prerequisites", "Verify" and "Before Submitting"
- Decision: The local checks leave out `poetry run python tests/ci/check_rules.py all`. The Poetry version is given as "Latest".
- Rule checked: No rule covers what the contributor guide must list. `AGENTS.md` says CI runs the code rule checks. CO-12 pins Poetry, never `latest`, but it applies to the project files, the Dockerfile and CI, not to this guide. CI and the Dockerfile use 2.4.3.
- Why it matters: A contributor can pass every listed check and still fail CI.
- Recommendation: Add the rule check command and name the pinned Poetry version.
- Resolution: `CONTRIBUTING.md` lists the code rule checks and Poetry 2.4.3. Architect decision, 2027-01-02.

### F-6 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/GETTING_STARTED.md`, SOC 2 Step 3 and HIPAA Step 3
- Decision: The reader copies a supplement to `templates/my_soc2_supplement.csv` or `templates/my_hipaa_supplement.csv`, then fills in real answers.
- Rule checked: No rule covers supplement answers. CO-1 keeps organization data under `./var`, but it names only the SQLite file and evidence. The brief §5 says `templates/` holds the CSV templates. `.gitignore` does not ignore these two file names.
- Why it matters: An organization's control gaps could be committed to git by mistake.
- Recommendation: Decide where filled supplements belong, for example under `var/`.
- Resolution: `.gitignore` ignores `templates/my_*.csv`. Architect decision, 2027-01-02.

### F-7 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/csflite-spec-brief.md` §5, Boundary Rules
- Decision: "`tools/` modules do not import from `csflite/`."
- Rule checked: No standards row or ADR that I searched states this. The code does follow it today: `tools/` imports only the standard library and pandas. I could not tell whether the old §5 had the same line.
- Why it matters: The brief is the binding document. This is a new rule with no check, unless it was there before.
- Recommendation: Approve it as a `standards.md` row with a mechanism, or reword it as a description.
- Resolution: The brief line is now a description, not a rule. Architect decision, 2027-01-02.

### F-8 — unstandardized_pattern — flag

- Status: Fixed
- Location: `docs/specs/standards.md`, row CO-19
- Decision: The Install status column reads `retired`.
- Rule checked: The header of `standards.md` lists `unbuilt`, `installed` and `proven` only. Plan task T-89 asks for CO-19 to be retired.
- Why it matters: Retiring a rule is a new state that the file does not define.
- Recommendation: Add `retired` to the header's vocabulary.
- Resolution: The `standards.md` header defines `retired`. Architect decision, 2027-01-02.

### F-9 — missing_required_element — flag

- Status: Fixed
- Location: plan tasks T-85 to T-90; `harness/drafts/phase4-web-interface/`
- Decision: The step 13 work is committed while all six tasks read `todo`. A draft amendment changes the T-85 check.
- Rule checked: `AGENTS.md`, "Tasks": a task is done only when its check passes. The current T-85 check allows only the files of T-1, T-2, T-4, T-5, T-18 and T-85 to differ from the approval commit. Earlier steps changed `AGENTS.md` and `schema.md`, so it cannot pass. The draft's reason is therefore correct.
- Why it matters: Step 13 is not verified until the checks run. The draft `ADR-0017` already reads "Accepted" and says the architect overrides, but the amendment is not applied. Until then no decision record allows the check change.
- Recommendation: The architect decides on the amendment. If approved, apply it, then run `mark-done.sh` for T-85 to T-90 and report the real output.
- Resolution: The architect applied amendment 4 (commit 8e7ef3e). T-85 to T-90 passed and are marked done. Architect decision, 2027-01-02.

## What was checked

Files read: the spec brief, `GETTING_STARTED.md`, `README.md`, `CONTRIBUTING.md`, `AGENTS.md`, `standards.md`, `standards-gaps.md`, `schema.md`, the plan (to line 130 and the step 13 rows), the check script, and the three draft amendment files. `architecture.md`, design and crosswalk files were searched, not read in full.

Passed:

- Environment variables: the brief §3 table matches `.env.example` (eight variables), `docker-compose.yml` and `settings.py`. Defaults and public mode rules match (CO-8, CO-20, INV-14, INV-20).
- Database path `/data/csflite.db`, loopback port publishing, user 10001, one worker and separate migrations match the code (INV-15, INV-25, INV-26).
- Scoring boundary: `scoring.py` calls `assess_helpers.py` and computes no score. It sorts and names rows as described (CO-3, CO-6).
- Brief §6 models match `models.py`, including immutable Results (INV-8).
- Brief §5 tree and `AGENTS.md` layout: the named source and test files exist. Each `tools/` module has its test (CO-10).
- Brief §3 import columns are consistent with `IMPORT_COLUMNS` in `forms.py`.
- `AGENTS.md` and CO-11 now name only `boto3` as banned, matching `pyproject.toml` (CHK-0024 F-1).
- `GETTING_STARTED.md`: the button labels exist in the templates. Its Compose commands are ones `smoke.py` uses. The network steps agree with design §10 and §11. The guide was not run.
- No CLI run instructions were found in the step 13 docs. Remaining mentions in the roadmap, ADRs and check records are history.
- `standards.md` §7 counts agree with its tables: 20 conventions with 1 retired, 37 invariants, 55 installed, 5 in part, 10 of 12 failure modes.
- G-5 is marked resolved, and the brief no longer names `path_config.json` as a way to resolve paths. G-23 (brief §8 against CO-15) is still open and was not treated as settled.
- INV-29: no compliance claim was seen in the README or the brief.
- The draft amendment changes one check and no task scope. Its patch lists `ADR-0017` in both the plan and the check script.

The standards record has no section titled "Review checklist", so none was run.

No facts from stored memory were used.
