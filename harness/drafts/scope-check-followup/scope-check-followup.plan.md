---
plan: scope-check-followup
scope_doc: docs/scopes/scope-check-followup.scope.md
status: draft
round_limit: 3
---

# Plan scope-check-followup — Fix the three open findings of CHK-0006

> Draft. Not approved. The architect sets the scope to `status: ready for plan`, then runs `harness/loop/approve.sh scope-check-followup`.
> After approval only the Status column changes, and only `mark-done.sh` changes it.

## What this plan delivers

Two tests that fail when the code they guard is removed, and docs that say exactly when `scope-check.sh --all` warns and when it fails (CHK-0006 #1, #2 and #3).

## Branch and base commit

- Branch `fix/scope-check-followup`, based on `master`. It cites CHK-0006, which is in PR #88 and not yet on `master`.
- Checks compare against a fixed base commit, `4fce48b1cb26957058e8a9de279198d2f2cf979e` (`master` when this plan was drafted), not `origin/master` (CHK-0007 #2).
- Repo-wide searches skip this plan's own scope, because the scope quotes the old wording (CHK-0008 #1).

## How the tests are proved

These two tests pass today, so "write the test, watch it fail" does not apply in the usual way. The proof is a mutation run. The check copies `harness/loop` and the scope template into a temporary folder, removes the fix there, and runs the test:

- With the fix in place, the strengthened test must pass.
- With the fix removed in the copy, the same test must fail.

The real repo is never touched by the mutation.

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

| ID | Task | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|
| T-1 | Strengthen `test_approve_refuses_template_scope`: set the repo's template status to `ready for plan` first, so only the template refusal can refuse it, and assert the message says "template itself". | — | `bash harness/plans/scope-check-followup/scope-check-followup.check.sh T-1` | 3 | todo |
| T-2 | Strengthen `test_empty_row_id_fails`: give the fixture record a row with an empty first cell, so only the empty-ID check can reject it, and assert the message says "empty Row ID". | T-1 | `bash harness/plans/scope-check-followup/scope-check-followup.check.sh T-2` | 3 | todo |
| T-3 | Reword the scopes row of `AGENTS.md` and the P-11 row of `harness/rules.md`: `--all` warns only for a plan whose `scope_doc` is not a file, and fails on a scope outside the repo or one that fails the check. | T-2 | `bash harness/plans/scope-check-followup/scope-check-followup.check.sh T-3` | 3 | todo |

## How the tasks cover the scope

| Success criterion | Task |
|---|---|
| SC-1 | T-1 |
| SC-2 | T-2 |
| SC-3 | T-3 |
| SC-4 | T-1, T-2, T-3 |

## Rules from the standards record

| Rule | How it is checked |
|---|---|
| P-1 A task is done only when its check passes | `check.sh` exit code, through `mark-done.sh` |
| P-11 Every scope follows the template | `scope-check.sh --all` in gate G-1 |
| Files in `docs/` change only if the approved plan lists them | Only this plan's scope file changes in `docs/`. Each check confirms it. |

## Files this plan changes

- `harness/loop/tests/test_scope_check.py` (two tests)
- `AGENTS.md` (the scopes row)
- `harness/rules.md` (the P-11 row)
- `docs/scopes/scope-check-followup.scope.md` (this plan's scope, written during PLAN)

`harness/loop/planlib.py` and the three shell scripts do not change.

## Not in this plan

See scope §5: the four low findings, any code change, mutation testing in CI, and the jig carry-over.

## Open items for the architect

1. **Scope OI-1: approval may be blocked.** If PR #89 merges before this plan is approved, `CURRENT` becomes `fix-scope-citations`, whose T-1 is `todo` (accepted by hand, CHK-0008). `approve.sh` then refuses this plan. Options:
   - **A.** Approve this plan before #89 merges. On `master` today `CURRENT` is `scope-check-fixes`, all done.
   - **B.** After #89 merges, empty `harness/plans/CURRENT` by hand as a release step, as planned for jig's `01-loop-scripts`. This is the usual way to close a plan whose task you accepted by hand.
   - Recommendation: B. It does not depend on merge order, and it is the same release step jig will use.
