---
reviewed: branch feat/phase4-web-interface against origin/master (commits eaf17ea and 24211c4)
reviewer: architecture
verdict: findings
findings_count: 5
date: 2027-01-02
review_file: docs/specs/checks/CHK-0026-smoke-ci-status-closeout.md
---

# Review: all smoke steps in CI, and review-finding statuses

The verdict is findings, all severity flag; the most important is F-1, because by my reading the new CI job will fail at smoke step 9 on a GitHub runner.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Open | Smoke steps 9 and e2e are likely to fail on a Linux runner when the temporary folder is deleted |
| F-2 | standard_violation | flag | Open | An agent set the statuses, and the architect's delegation is not recorded in the repo |
| F-3 | unstandardized_pattern | flag | Open | Some closures have no record of the decision in the working files |
| F-4 | standard_violation | flag | Open | Some findings are marked `Fixed` where the records define `Accepted` |
| F-5 | standard_violation | flag | Open | A CI file and `docs/` files were changed with no approved plan |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Open
- Location: `.github/workflows/container.yaml` lines 19 to 26. `tests/container/smoke.py` `prepare_data_dir()` (lines 986 to 997), `main()` (line 1004), `step_9()` and `step_e2e()`.
- Decision: CI now runs steps 4 to 10 and `e2e`, which it did not run before. Steps 9 and `e2e` store evidence under `/data/evidence/<assessment id>/`.
- Rule checked: no rule covers this. INV-24 names Black, Ruff, Bandit and pytest only, not the smoke check.
- What I found by reading, not running:
  - The container runs as uid 10001 (`Dockerfile`, `USER csflite`).
  - Nothing sets the folder permissions for uploads. Django therefore creates the evidence folders with the default mode, normally 755, owned by 10001.
  - A GitHub runner runs the script as a different, non-root user. That user cannot delete anything inside those folders.
  - `tempfile.TemporaryDirectory` then raises `PermissionError` when it cleans up. `main()` does not catch it. The step exits with an error after its checks pass.
  - In step 9, "Remove" deletes the file but leaves the folder, so step 9 is affected too. The loop stops there, so step 10 and `e2e` would not run.
  - The comment at lines 991 and 992 says the script can still delete the container's files. That holds for files directly in the folder, not for files in subfolders.
- Why it matters: the change is meant to catch problems before a merge. As read, it would turn every pull request red. A run as root, or with user remapping, would hide this.
- Recommendation: check the pull request's CI run before merging. If step 9 fails as described, fix the cleanup in `smoke.py`, for example by removing the container-owned files from inside a container. The plan says `smoke.py` is not a locked test.

### F-2 — standard_violation — flag

- Status: Open
- Location: all `docs/specs/checks/` edits in commit 24211c4.
- Decision: an agent changed 89 statuses and added "Resolution" lines.
- Rule checked: `docs/specs/checks/README.md`, "Reviewer runs": "The architect sets each finding's status." `harness/reviewers/architecture.reviewer.md` says "A person later changes it". Neither has a rule ID or strength word. The caller says Erik asked for this on a decision card. The card text I was given says "Close all three" and "record keeping". It does not itself say that an agent may set statuses. `standards-gaps.md` §7, "Recorded overrides", has no entry for it.
- Why it matters: a later reader cannot tell whether the architect or an agent set these statuses. CHK-0015 F-2 raised the same problem for an unrecorded approval.
- Recommendation: add a row to `standards-gaps.md` §7 that names the decision card, its date and its scope. Or the architect confirms the statuses in the pull request and records that.

### F-3 — unstandardized_pattern — flag

- Status: Open
- Location: CHK-0012 F-1, F-2 and F-3. CHK-0013 F-3, F-6 and F-7.
- Decision: these are closed on "Architect decision" or "the architect approved". The instruction was to close only findings the repo shows were decided.
- Rule checked: no rule covers what counts as evidence of a decision. I searched `docs/specs/` and `harness/` and found no separate record for these.
  - CHK-0012 F-1: no date or commit is given. `GETTING_STARTED.md` does have the `var` steps. The finding also asked whether the smoke check should run against the real `./var`. No answer is recorded, and the script still uses a temporary folder.
  - CHK-0012 F-2: cites commit e9ee027. The locked test edit has no row in `standards-gaps.md` §7.
  - CHK-0012 F-3: cites PR #104. The finding asked to write "clock minute" into §6. §6 does not say it. A merged pull request alone does not show that this point was decided.
  - CHK-0013 F-3, F-6 and F-7: "Accepted with no change", citing commit 44f7480.
- Limit: I had no shell and could not read commit messages or pull requests. The cited commits may well hold these decisions.
- Why it matters: "Accepted" closes a question for good. If no decision exists, the question is lost.
- Recommendation: confirm that the text of e9ee027, 44f7480 and PR #104 states each decision. Reopen any it does not, or have the architect confirm them now.

### F-4 — standard_violation — flag

- Status: Open
- Location: for example CHK-0017 F-1 and F-2, CHK-0019 F-2 and F-3, CHK-0015 F-2. Also behaviour that was confirmed and written down: CHK-0014 F-4, CHK-0019 F-5, CHK-0020 F-4, CHK-0021 F-5.
- Decision: these are marked `Fixed`.
- Rule checked: `docs/specs/checks/README.md`, status table. `Fixed` means "Code changed; the fix is named in that finding's Resolution". `Accepted` means "Behaves as designed. Reasoning recorded". No rule ID. In these cases the code did not change in response. An override or the existing behaviour was recorded.
- Why it matters: a reader would think the removed assertions came back, or that the behaviour changed.
- Recommendation: the architect chooses. Either mark these `Accepted`, or widen the meaning of `Fixed` to include a record-only fix. The second also covers the many findings about record text.

### F-5 — standard_violation — flag

- Status: Open
- Location: `.github/workflows/container.yaml` and `docs/specs/checks/` (17 files or fewer, all status edits).
- Decision: the work was done with no jig plan.
- Rule checked: `AGENTS.md`, "Execution Loop": "Every piece of work goes through six stages, no exceptions" and "Never skip PLAN". "What you must never change" allows `docs/` edits only when an approved plan lists them. Its one exception is saving a new review unchanged. No rule ID or strength word.
- Why it matters: the decision card may be the architect's approval, but the rule makes no exception for small work.
- Recommendation: the architect accepts this as a recorded override, in the same `standards-gaps.md` §7 row as F-2, or asks for a plan.

## What was checked

- CO-12 (pinned tools): passes. The job uses `ubuntu-24.04` and `actions/checkout@v7.0.1`. The change adds no tool or dependency.
- INV-24: not changed by this diff. Whether the smoke job is a required merge check is a GitHub setting (G-16). I could not see it.
- `architecture.md` §3 CI row: passes. It already lists "the container smoke check".
- The workflow loop covers every key in `STEPS`: 2 to 10 and `e2e`. A failing step stops the job under the default shell.
- Secrets: passes. The script still makes its own random key and password.
- Steps 2 to 8 and 10: I saw no cleanup problem like F-1, because they create no subfolders in `/data`. I did not run any step.
- Counts: the diff closes 89 findings, which matches the commit subject. 11 stay `Open`: CHK-0006 #5 to #8, CHK-0007 #2, #5, #7 and #8, and CHK-0012 F-4 to F-6. Leaving them open fits the instruction. CHK-0012 F-4 is still true in `schema.md`.
- Summary tables and detail sections: the statuses agree in the diff.
- Resolutions spot-checked against the repo, and found to hold:
  - CHK-0005 #11 (CHK-0008).
  - CHK-0007 #1 (release section), #4 (G-26) and #9 (roadmap footer).
  - CHK-0011 F-1, F-2, F-3, F-5, F-6, F-7 and F-10.
  - CHK-0012 F-1, the documentation part only.
  - CHK-0013 F-1 (INV-17).
  - CHK-0014 F-4 (F-9).
  - CHK-0015 F-1 and F-2.
  - CHK-0016 F-3 and F-4.
  - CHK-0017 F-3 and F-5, and CHK-0018 F-1 and F-3 (INV-33, INV-36).
  - CHK-0019 F-5 and CHK-0020 F-4 (F-11).
  - CHK-0021 F-5 (F-8).
  - CHK-0023 F-2, F-3 and F-4.
- Not checked: the other resolutions among the 89, and every cited commit hash and pull request number.
- No change to a data table, route, dependency, login rule, storage choice, module split, ruleset or `AGENTS.md`.
