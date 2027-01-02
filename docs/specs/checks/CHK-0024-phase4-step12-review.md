---
reviewed: feat/phase4-web-interface against 1475da7, plan phase4-web-interface step 12 (T-81 to T-84), with the unapplied amendment 3 in harness/drafts/phase4-web-interface/
reviewer: architecture
verdict: findings
findings_count: 5
date: 2027-01-02
review_file: docs/specs/checks/CHK-0024-phase4-step12-review.md
---

# Review: Phase 4 step 12, retire the CLI

The CLI and its path config are removed as the plan and design describe, but some records still say the removed Ruff ban exists, and amendment 3 is not yet in the records.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | unstandardized_pattern | flag | Accepted | `AGENTS.md` and CO-11 still say Ruff bans `tools.governance_check`, and no later task clearly fixes either |
| F-2 | missing_required_element | flag | Fixed | A test is already removed, but the amendment and ADR-0016 that allow it are still drafts |
| F-3 | unstandardized_pattern | flag | Fixed | The golden files can no longer be re-recorded by any written method |
| F-4 | unstandardized_pattern | flag | Accepted | Technical debt TD-2 is fixed by this step but is still listed as open |
| F-5 | missing_required_element | flag | Fixed | Some code comments still describe the CLI and its Ruff ban as present |

## Findings

### F-1 — unstandardized_pattern — flag

- Status: Accepted
- Location: `AGENTS.md` line 7. `docs/specs/standards.md` line 56 (CO-11) and line 64 (CO-19). `pyproject.toml` `banned-api`.
- Decision: T-83 removes the `tools.governance_check` ban from `pyproject.toml` and leaves the records unchanged.
- Rule checked: CO-11 in `standards.md` says the `TID251` rules "ban `boto3` and `tools.governance_check`". `AGENTS.md` line 7 says the same. The code now bans only `boto3`. CO-19 still shows `installed`, with the removed ban as its mechanism. The reviewer instructions require a finding where a record and the code disagree.
- Why it matters: Agents read `AGENTS.md` first, and it now describes a check that does not exist. T-89 retires CO-19, but its text does not name CO-11. T-88 rewrites only the Architecture section of `AGENTS.md`, and line 7 is in the Commands section. So both stale lines can survive the whole plan.
- Recommendation: Decide who fixes them. One choice is to cover CO-11 under T-89 and line 7 under T-88, and to say so in the decision on this finding. Changing `AGENTS.md` or `standards.md` now would be outside T-83's listed files.
- Resolution: Fix in step 13: `AGENTS.md` line 7 under T-88, CO-11 under T-89. Architect decision, 2027-01-02.

### F-2 — missing_required_element — flag

- Status: Fixed
- Location: `tests/test_golden_pipeline.py` (`test_published_examples_match_recording` removed). `harness/drafts/phase4-web-interface/` (`amendment-3.patch`, `ADR-0016-phase4-plan-amendment-3.md`, `apply-amendment.sh`).
- Decision: The change removes a test that the plan gate runs (G-4), before the amendment is applied.
- Rule checked: `AGENTS.md`, "What you must never change", lists checks and tests. ADR-0015 says a further amendment "needs its own ADR and the architect's override". ADR-0016 exists only as a draft, outside `docs/specs/adr/`. The caller says the architect approved both changes on 2027-01-02. I cannot confirm that from the repository.
- Why it matters: Until the amendment is applied, no record in the repository allows the removal. T-84 also cannot pass: its current search matches `governance_checklist` in `tools/assess_helpers.py`.
- Recommendation: The architect applies amendment 3 and commits it in the same pull request as step 12, then T-84 is marked done. The patch text matches what the ADR says: it adds `\b` to one search, adds ADR-0016 to the check script's list, and adds a plan note and table row. The examples test only compared files that T-81 deletes. The three other golden tests remain.
- Resolution: The architect applied amendment 3 (commit 5826c96). T-84 is done. Architect decision, 2027-01-02.

### F-3 — unstandardized_pattern — flag

- Status: Fixed
- Location: `tests/fixtures/golden/README.md`, "Re-recording". `tests/test_golden_pipeline.py` lines 7 to 9.
- Decision: The re-record command is removed. The README says "The command is in git history" and still says to re-record after a deliberate behaviour change.
- Rule checked: INV-9 requires web exports to be byte-identical to `tests/fixtures/golden/`. No rule or decision says how those files are made once the CLI is gone.
- Why it matters: A deliberate change, such as a new weight in `csf_lookup.csv`, will fail the golden tests. The only written method points to a program that no longer exists. The next person will invent one, and that sets a precedent.
- Recommendation: Decide how the files are re-recorded, for example by calling `tools/assess_helpers.py` and `write_to_csv()` as the golden test does. Record that in the README or a decision record. An open gap in `standards-gaps.md` is another choice.
- Resolution: `tests/fixtures/golden/README.md` says to re-record with the scoring code. Architect decision, 2027-01-02.

### F-4 — unstandardized_pattern — flag

- Status: Accepted
- Location: `docs/development_roadmap.md` line 192 (TD-2).
- Decision: `config/path_config.json` is deleted. TD-2 stays in the Known Technical Debt table as open.
- Rule checked: `AGENTS.md`, "Known Issues", says open debt is tracked in that table. TD-2 names a file that no longer exists. No task closes it. T-18 was the only task allowed to change the roadmap. Decision 17 leaves only the Phase 4 status to the architect.
- Why it matters: The debt list reports a fault that cannot happen any more.
- Recommendation: The architect closes TD-2, perhaps with the roadmap status update at release approval. Line 102 ("Retire `governance_check.py`") can be ticked then.
- Resolution: Close TD-2 at release approval. Architect decision, 2027-01-02.

### F-5 — missing_required_element — flag

- Status: Fixed
- Location: `tests/ci/check_rules.py` line 7. `tests/test_assess_helpers.py` line 209. `tests/test_golden_pipeline.py` lines 3 to 5.
- Decision: Step 12 leaves three comments that mention the CLI or its ban.
- Rule checked: Plan task T-84 says "no code, test or config file names the CLI". Its search looks only for `governance_check`, `path_config` and `get_paths`, so it cannot see these. `check_rules.py` says "Ruff holds the two import bans, CO-17 and CO-19". Only CO-17 remains. The other two comments say "The CLI gets its order" and "while the CLI still exists".
- Why it matters: The comments are now false, and the passing search will suggest the sweep was complete.
- Recommendation: Fix the three comments within step 12, or accept them as history. Test files may be locked, so the architect should decide about the two in tests.
- Resolution: The three comments are updated. Architect decision, 2027-01-02.

## What was checked

- Plan T-81: `tools/governance_check.py`, `tests/test_governance_check.py`, `config/path_config.json`, `input/` and `output/` are gone. Passed.
- Plan T-82: `get_paths()`, its `__all__` entry and both tests are removed. The unused imports went with them. No code, test or config file still names `get_paths`. Passed.
- Plan T-83: the ban and the deleted test's Ruff exception are removed from `pyproject.toml`. The `boto3` ban stays (CO-17). Passed, apart from F-1.
- Plan T-84: a search outside `harness/` and the check records found no code, test or config use of the CLI module, `path_config` or `get_paths`. The amended search (`governance_check\b`) does not match `governance_checklist` or `governance_checks_template.csv`. Comments are in F-5.
- CO-3 and CO-4: `tools/assess_helpers.py` is not in the diff. I did not run the diff against baseline `20299b4`.
- INV-9 and design §15: the two scoring parity tests in `tests/test_golden_pipeline.py` remain, as do the web, import and evidence parity test files. Design §15 lists the same deletions. Passed.
- CO-10: no `tools/` file lost its matching test while still existing. Passed.
- CO-15: the checklist template is unchanged. Passed.
- INV-26 and delivery: the Dockerfile copies no removed path. A search of the Python, YAML and TOML files found no use of `input/`, `output/` or `config/`. `.dockerignore` and `.gitignore` still list the old folders, which only keeps any leftover local data out. Passed.
- Plan status: the plan diff changes only the status column for T-81 to T-83 (P-2). T-84 is still `todo`.
- Plan "Files this plan changes outside code": the diff changes nothing under `docs/`, `README.md` or `AGENTS.md`. Passed.
- Amendment 3 scripts: `planlib.write_sha` and `verify_sha` exist. `apply-amendment.sh` rewrites the approval hash by hand, not through `approve.sh`. ADR-0016 says the architect overrides the rule for this amendment. I did not run the script or the patch.
- One older record gap, not caused by this step and not counted as a finding: amendment 2 says ADR-0015 joined the plan's file list, but the plan's table has no ADR-0015 row. Only the check script has it. The amendment 3 patch does not add it.
- Stale CLI text in the spec brief, `README.md`, `docs/GETTING_STARTED.md`, `docs/CONTRIBUTING.md` and the Architecture section of `AGENTS.md` is assigned to T-85 to T-88, so it is not a finding here. Those docs tell readers to run a program that is now gone until those tasks are done.
- Not run: I only read and searched files. I did not run the tests, Ruff, the plan checks or the gate.
