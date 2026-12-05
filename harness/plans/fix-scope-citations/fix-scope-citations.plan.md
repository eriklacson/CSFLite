---
plan: fix-scope-citations
scope_doc: docs/scopes/fix-scope-citations.scope.md
status: approved
round_limit: 3
---

# Plan fix-scope-citations — Point stale citations at the converted Phase 4 scope

> Draft. Not approved. The architect sets the scope to `status: ready for plan`, then runs `harness/loop/approve.sh fix-scope-citations`.
> After approval only the Status column changes, and only `mark-done.sh` changes it.

## What this plan delivers

The three citations of old Phase 4 scope headings point at the section and row IDs that now hold the same text (CHK-0005 #11).

## Base commit

The check compares against a fixed base commit, `4fce48b1cb26957058e8a9de279198d2f2cf979e` (`master` when this plan was drafted), not against `origin/master`. So the check still tests the real change after merge. This applies the lesson of CHK-0007 #2.

## Tasks

| ID | Task | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|
| T-1 | Replace the three citations: G-1 scope "Out of scope" with scope §5 NG-2; G-3 scope "In scope" with scope §4 D-4; CO-4 scope "What carries over unchanged" with scope §5 NG-8. Change nothing else. | — | `bash harness/plans/fix-scope-citations/fix-scope-citations.check.sh T-1` | 3 | todo |

## How the tasks cover the scope

| Success criterion | Task |
|---|---|
| SC-1 | T-1 |
| SC-2 | T-1 |
| SC-3 | T-1 |

## Rules from the standards record

| Rule | How it is checked |
|---|---|
| P-1 A task is done only when its check passes | `check.sh` exit code, through `mark-done.sh` |
| Files in `docs/` change only if the approved plan lists them | Only `docs/specs/standards.md`, `docs/specs/standards-gaps.md`, and this plan's scope file. T-1 checks it. |

## Files this plan changes

- `docs/specs/standards.md` (CO-4, one line)
- `docs/specs/standards-gaps.md` (G-1 and G-3, two lines)
- `docs/scopes/fix-scope-citations.scope.md` (this plan's scope, written during PLAN)

## Not in this plan

See scope §5.

## Open items for the architect

1. Scope OI-1: CO-4 will cite NG-8, which CHK-0007 #8 may move later. Accept that a later plan re-points CO-4 if it does?
