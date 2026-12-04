# CHK-0008: Fix Scope Citations Report

## Date

2026-12-04

## Scope

Plan `fix-scope-citations` (`harness/plans/fix-scope-citations/`, scope `docs/scopes/fix-scope-citations.scope.md`). It fixes CHK-0005 #11: three records cited headings of the Phase 4 scope that no longer exist after its conversion to the scope template.

REPORT stage. Written by the agent on the architect's instruction, with the architect's decision on finding 1.

## Findings

| # | Status | Finding |
|---|---|---|
| 1 | Accepted | T-1's check flags this plan's own scope, so it can never pass; the architect accepted T-1 by hand |

---

## 1. T-1's check flags this plan's own scope

**Status:** Accepted

**Location:** `harness/plans/fix-scope-citations/fix-scope-citations.check.sh`, the SC-2 search; `docs/scopes/fix-scope-citations.scope.md` D-1 to D-3

**Reproduction:**

```
running: bash harness/plans/fix-scope-citations/fix-scope-citations.check.sh T-1
FAIL T-1: old scope headings still cited: docs/scopes/fix-scope-citations.scope.md:39, docs/scopes/fix-scope-citations.scope.md:40, docs/scopes/fix-scope-citations.scope.md:41
NOT DONE: T-1 check exited 1. Status unchanged.
```

The check searches `docs/` for citations of the old headings. It excludes the Phase 4 scope and the check records, as SC-2 says, but not this plan's own scope. That scope's deliverables D-1 to D-3 quote the old citations to describe the change. So the check fails on its own plan, not on the work. The check is locked by the approval hash.

**Why it matters.** A task is done only when its check passes (P-1). This check cannot pass, so `mark-done.sh` cannot mark T-1 done.

**Options considered.**
- Reword D-1 to D-3 so the check passes. Rejected: it changes the scope to satisfy the check.
- A new plan with a corrected check. Rejected as too slow for a check fault.
- The architect accepts T-1 by hand, here. Chosen.

**Resolution.** The architect accepted T-1 by hand on 2026-12-04, after the facts below were shown. T-1's Status stays `todo` in the plan, because only a passing check may mark it done. This is the same handling as `phase4-descope` T-9 (CHK-0007 #1).

**Lesson for jig.** A check that searches the whole repo must exclude the plan's own scope, which quotes what it changes. Tracked with CHK-0007 #2 for eriklacson/jig#6.

---

## What passed

- The three citations, compared with the plan's fixed base commit `4fce48b`:
  - `docs/specs/standards-gaps.md` G-1: scope "Out of scope" → `scope §5 NG-2`
  - `docs/specs/standards-gaps.md` G-3: scope "In scope" → `scope §4 D-4`
  - `docs/specs/standards.md` CO-4: scope "What carries over unchanged" → `scope §5 NG-8`
- Exactly three lines changed in those two files (3 removed, 3 added). No other file in `docs/` changed apart from this plan's scope and this record.
- Each new ID holds the text the old citation pointed at: NG-2 is tenancy, D-4 is the result snapshot per assessment, NG-8 is `assess_helpers.py` unchanged.
- The SC-2 part of the check finds no old-heading citation outside this plan's scope.
- Approval hash: `verify_sha("fix-scope-citations")` passes.
- Gate: `scope-check.sh --all` passes every scope; `poetry run pytest` 39 passed.

## Release approval

Rows the scope covers, compared with the records:

| Row | Scope expects | Record |
|---|---|---|
| `standards.md` CO-4 | Cites scope §5 NG-8 | Done |
| `standards-gaps.md` G-1 | Cites scope §5 NG-2 | Done |
| `standards-gaps.md` G-3 | Cites scope §4 D-4 | Done |

Open at release: scope OI-1 was not decided. If a later plan moves NG-7 to NG-9 (CHK-0007 #8), it must re-point CO-4 too.

**T-1 accepted by hand by:** the architect **Date:** 2026-12-04

**Approved for release by:** ________________ **Date:** ____________
