---
doc: scope
scope: fix-scope-citations
spec_outcomes: []
status: draft
version: 0.1
date: 2026-12-04
---

# Scope fix-scope-citations — Point stale citations at the converted Phase 4 scope

> CHK-0005 #11: three records cite headings of the Phase 4 scope that no longer exist, because plan `scope-template-check` converted the scope to the scope template.
> Drafted by the agent for the architect to review. The architect sets `status: ready for plan` when it is accepted.

## 1. What this scope delivers

The three citations of old Phase 4 scope headings point at the section and row IDs that now hold the same text.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `docs/specs/standards.md` | CO-4 |
| `docs/specs/standards-gaps.md` | G-1 |
| `docs/specs/standards-gaps.md` | G-3 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | G-1 cites scope §5 NG-2, G-3 cites scope §4 D-4, and CO-4 cites scope §5 NG-8 | Plan check T-1 |
| SC-2 | No citation of an old Phase 4 scope heading remains in `docs/` outside the scope's own header note and the check records | Plan check T-1 |
| SC-3 | Nothing else changes: only those three lines differ from the base commit | Plan check T-1 |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | G-1 citation | `docs/specs/standards-gaps.md` G-1: scope "Out of scope" becomes scope §5 NG-2 |
| D-2 | G-3 citation | `docs/specs/standards-gaps.md` G-3: scope "In scope" becomes scope §4 D-4 |
| D-3 | CO-4 citation | `docs/specs/standards.md` CO-4: scope "What carries over unchanged" becomes scope §5 NG-8 |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | Moving the "carries over unchanged" rows NG-7 to NG-9 out of §5 | CHK-0007 #8. Needs its own decision. See OI-1. |
| NG-2 | The other open findings in CHK-0005, CHK-0006 and CHK-0007 | Tracked separately |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | CO-4 will cite NG-8, which CHK-0007 #8 may later move out of "Not in this scope" | If it moves, CO-4 needs re-pointing again | Nothing now. A later plan that moves NG-7 to NG-9 must update CO-4 too. |
