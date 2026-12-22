---
doc: scope
scope: architecture-reviewer
spec_outcomes: []
status: ready for plan
version: 0.4
date: 2026-12-22
---

# Scope architecture-reviewer — Pilot jig's architecture reviewer in CSFLite

> jig scope `06-architecture-reviewer` builds a read-only architecture reviewer that works in any repo and in six coding tools. CSFLite is its pilot. This scope adopts jig's files unchanged, maps them to CSFLite's paths, and runs the reviewer once on a real past change.
> The pilot reviews plan `phase4-descope` (PR #78), chosen by the architect on 2026-12-11. CHK-0007 already reviewed it, so it gives a baseline to compare with.
> Drafted by the agent. Accepted by the architect on 2026-12-11 (`status: ready for plan`).
> Version 0.2, 2026-12-12: D-2 follows the three design decisions the architect approved for jig plan `02-architecture-reviewer`.
> Version 0.3, 2026-12-19: jig renumbered its scopes `02-architecture-reviewer` and `03-reviewer-fixes` to `06-architecture-reviewer` and `07-reviewer-fixes` (jig decision 0001). References updated. OI-1 now waits for both.
> Version 0.4, 2026-12-22: D-2 adds table rows for the standards record and the file of gaps. OI-1 and OI-2 are closed. The architect directed that D-1 to D-3 be edited directly, with no plan. SC-1 to SC-3 were checked by hand.

## 1. What this scope delivers

CSFLite has jig's architecture reviewer, unchanged, with its reviews saved as `CHK` records, and one real review run that is compared with an earlier review of the same change.

## 2. Rows it covers

None. This scope adds harness files. It builds no row in a build record.

| Record | Row ID |
|---|---|
| | |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | The shared prompt and the six pointer files are byte-identical to jig at the commit this plan names | Plan check T-1 |
| SC-2 | `AGENTS.md` maps the reviewer and reviews to CSFLite paths, and says when to call the reviewer | Plan check T-2 |
| SC-3 | `docs/specs/checks/README.md` says a reviewer's review is saved there as a `CHK` record | Plan check T-2 |
| SC-4 | One review run on a past change is saved as a new `CHK` record, with no file changed by the reviewer itself | Plan check T-3 |
| SC-5 | The new review cites only rules, invariants and gaps that exist in `docs/specs/standards.md` and `docs/specs/standards-gaps.md` | Plan check T-3 |
| SC-6 | The tests, the harness tests and the scope check still pass | `poetry run pytest && poetry run pytest -q harness/loop/tests && bash harness/loop/scope-check.sh --all` |
| SC-7 | The architect compares the new review with CHK-0007 and records what it caught, what it missed and what it got wrong | human |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Reviewer files from jig | `harness/reviewers/architecture.reviewer.md`, `harness/reviewers/README.md` and the six pointer files, copied unchanged from jig |
| D-2 | `AGENTS.md` mapping | New rows in "How jig terms map to CSFLite files": reviewer → `harness/reviewers/`; review → `docs/specs/checks/CHK-NNNN-*.md`; standards record → `docs/specs/standards.md`; file of gaps → `docs/specs/standards-gaps.md`. The stage table says to call the reviewer at PLAN and VERIFY for every scope. The `docs/` line in "What you must never change" gains one exception: saving a review as a new `CHK` record in `docs/specs/checks/`. |
| D-3 | Checks README | `docs/specs/checks/README.md` notes that a reviewer's review is a `CHK` record and follows the same structure |
| D-4 | Pilot review | A new `CHK` record: the reviewer's review of plan `phase4-descope` (PR #78), saved by the caller |
| D-5 | Pilot comparison | A section in the same `CHK` record, written by the architect, comparing it with CHK-0007 |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | Any change to the shared prompt or the pointer files | They belong to jig. A fix goes to jig first, then is copied here. |
| NG-2 | New rules, invariants or checklists in `docs/specs/standards.md` | The reviewer reads the standards. It does not add to them. |
| NG-3 | Fixing what the pilot review finds | Each finding is dispositioned by the architect and handled in its own scope |
| NG-4 | Testing the reviewer in Codex, Cursor, Gemini CLI, Copilot and OpenCode | Covered by jig scope 06 SC-8. This session can run only Claude Code. |
| NG-5 | Edits to `VOCABULARY.md` | Done before this scope. The terms reviewer and review were added on 2026-12-11, by the agent at the architect's direction, the same as in jig. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | jig scopes `06-architecture-reviewer` and `07-reviewer-fixes` must be approved and built first | Closed 2026-12-22. Both are merged into jig `main` | Nothing |
| OI-2 | The jig commit that SC-1 pins to | Closed 2026-12-22. It is `390d3d0` | Nothing |
