---
doc: scope
scope: scope-check-followup
spec_outcomes: []
status: draft
version: 0.1
date: 2026-12-05
---

# Scope scope-check-followup — Fix the three open findings of CHK-0006

> CHK-0006 (PR #88) lists three findings left open after plan `scope-check-fixes`: two tests that pass with their fix removed, and wording that overstates what `scope-check.sh --all` does.
> Drafted by the agent for the architect to review. The architect sets `status: ready for plan` when it is accepted.

## 1. What this scope delivers

Two tests that fail when the code they guard is removed, and docs that say exactly when `scope-check.sh --all` warns and when it fails.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `harness/rules.md` | P-11 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | `test_approve_refuses_template_scope` fails when the template refusal in `approve()` is removed, and passes with it | Plan check T-1 (mutation run) |
| SC-2 | `test_empty_row_id_fails` fails when the empty-ID check in V-7 is removed, and passes with it | Plan check T-2 (mutation run) |
| SC-3 | `AGENTS.md` and rule P-11 say `--all` warns only for a plan whose `scope_doc` is not a file, and that it fails on a scope outside the repo or one that fails the check | Plan check T-3 |
| SC-4 | No code changes: `planlib.py` and the three shell scripts are identical to the base commit, and no other test changes | Plan checks T-1 to T-3 |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Template refusal test | `test_approve_refuses_template_scope` uses a copy of the template whose status is `ready for plan`, so only the template refusal can refuse it, and asserts the "template itself" message |
| D-2 | Empty Row ID test | `test_empty_row_id_fails` uses a record that has a row with an empty first cell, so only the empty-ID check can reject it, and asserts the "empty Row ID" message |
| D-3 | Corrected wording | The scopes row of `AGENTS.md` and the P-11 row of `harness/rules.md` |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | The four low findings of CHK-0006 (#5 to #8): `\\|`, weak Row ID matches, rows after a blank line, a deleted scope | Tracked in eriklacson/CSFLite#75. Low risk, no bypass found. |
| NG-2 | Changing `planlib.py` or any script | These findings are about tests and wording. The code is correct. |
| NG-3 | Mutation testing in CI | The mutation run lives in this plan's check only. A general mutation harness would be new tooling. |
| NG-4 | Carrying the fixes over to jig | After CSFLite proves them. Tracked in eriklacson/jig#6. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | `CURRENT` will name a plan with an open task | If PR #89 merges first, `CURRENT` is `fix-scope-citations`, whose T-1 stays `todo` (accepted by hand, CHK-0008). `approve.sh` refuses a new plan while `CURRENT` names a plan with open tasks. | Approving this plan |
