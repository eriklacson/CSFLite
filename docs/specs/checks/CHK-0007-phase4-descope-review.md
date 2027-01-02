# CHK-0007: Phase 4 Descope Review

## Date

2026-12-04

## Scope

Plan `phase4-descope` (`harness/plans/phase4-descope/`), approved 2026-11-22. T-1 to T-8 merged in PR #78, T-9 marked done in PR #79. The plan cuts Phase 4 to the container and moves the hosted profiles (DigitalOcean proof of concept, object storage, Postgres, cloud profiles) to Phase 7 (ADR-0011). Its scope was `docs/specs/phase-4/web-interface-scope.md`, later converted to the scope template by plan `scope-template-check` (PR #81, CHK-0005).

Independent review by a second agent for the REPORT stage, after merge. Read-only on the real repo. The PR #78 tip was re-checked in a throwaway clone.

## Findings

| # | Status | Finding |
|---|---|---|
| 1 | Accepted | T-9 is marked `done`, but its check never passed on the real change |
| 2 | Open | T-2 and T-9 compare against `origin/master`, so they cannot be re-run after merge |
| 3 | Accepted | PR #81 turned T-3 red; the content survived and `scope-check.sh` now covers the scope |
| 4 | Accepted | The plan's open item 4 (fixed paths for `CSFLITE_MEDIA_ROOT` and `CSFLITE_CSF_LOOKUP`) is not answered or tracked |
| 5 | Open | "Later releases add provisions" for hosts with temporary disk is in no roadmap phase |
| 6 | Accepted | ADR-0011 differs from the plan's approved Appendix A text |
| 7 | Open | `schema.md` OI-S1 still asks for a PostgreSQL test in the MVP build; G-1 does not note the cut |
| 8 | Open | The scope conversion filed "carries over unchanged" items under "Not in this scope" |
| 9 | Fixed | The roadmap footer still says last updated 2026-10-22 |

---

## 1. T-9 is marked `done`, but its check never passed on the real change

**Status:** Accepted

**Location:** `harness/plans/phase4-descope/phase4-descope.plan.md` T-9; `phase4-descope.check.sh`

**Reproduction:**

```
# on the PR #78 tip (722536a), base c06f6c6
FAIL T-9: docs/specs/csflite-spec-brief.md names the commercial product
```

The spec brief title already named the product before this plan. No line this plan added names it. On 2026-11-22 the architect accepted T-9 by hand, and commit 6a64907 records that T-9 should stay `todo`, because only a passing check may mark it done.

On 2026-11-28 the agent ran `mark-done.sh phase4-descope T-9` (commit a103e90, PR #79) on a branch cut from `master` after PR #78 merged. The check diffs against `merge-base HEAD origin/master`, which by then was `HEAD` itself. The diff was empty, so T-9 passed without testing anything. The agent reported it as a real pass. That was wrong.

**Why it matters.** The Status column is meant to be written only by a passing check. Here it was written by a check that tested nothing. The architect's real acceptance exists, but only in a commit message.

**Recommendation.** The architect confirms the 2026-11-22 manual acceptance of T-9 in this record's release section. The plan is locked, so its `done` stays. See #2 for the cause.

**Resolution.** The architect confirmed the manual acceptance in the release section below, 2026-12-05.

## 2. Checks compare against `origin/master`, so they cannot be re-run after merge

**Status:** Open

**Location:** `phase4-descope.check.sh` lines 49-53 (`base()`). The same pattern is in the check scripts of `scope-template-check` and `scope-check-fixes`.

After merge, T-2 fails (`docs/specs/adr/ADR-0006-self-hosted-container-delivery.md not changed`) and T-9 passes without testing anything. The two later plans ran `mark-done.sh` before their merges, so their passes were real, but their checks have the same weakness.

**Recommendation.** Pin the base commit at approval (for example in the plan front matter or the approval file), and scan only added lines where a check means "no new mention". Carry the fix to jig: it is a check-template design issue (eriklacson/jig#6).

## 3. PR #81 turned T-3 red

**Status:** Accepted

**Location:** `phase4-descope.check.sh` line 136

T-3 looks for `## In scope` and `## Out of scope`. The converted scope uses `## 4. Deliverables` and `## 5. Not in this scope`. The content survived: NG-3 still names Phase 7 and ADR-0011. The plan is locked and its check cannot change. `scope-check.sh` now enforces the scope's structure, and the cut rule (T-9's full-docs pass) still holds.

## 4. Open item 4 not answered or tracked

**Status:** Accepted

**Location:** `phase4-descope.plan.md` line 118

It asks whether `CSFLITE_MEDIA_ROOT` and `CSFLITE_CSF_LOOKUP` should become fixed paths, as `DATABASE_URL` did. No ADR, gap or issue entry records an answer.

**Recommendation.** Add a gap to `standards-gaps.md`, or an item to eriklacson/CSFLite#75.

**Resolution.** Both stay operator settings. Recorded as G-26 in `standards-gaps.md` (commit 8305e3e).

## 5. Temporary-disk hosts are in no roadmap phase

**Status:** Open

**Location:** ADR-0011 line 63; design lines 279 and 444; scope NG-4; `docs/development_roadmap.md`

The promise that later releases add provisions for hosts with only temporary disk is not held by any roadmap phase.

**Recommendation.** Add it to a roadmap phase, or record it in `standards-gaps.md`.

## 6. ADR-0011 differs from Appendix A

**Status:** Accepted

The title changed from "Wait for Usage" to "Move to Phase 7", one Context sentence was dropped, and the "No cloud cost before there is a user" bullet was removed. These were architect decisions on 2026-11-22, recorded in commits 6a64907 and c95a769. This entry is the record outside the commit history.

## 7. PostgreSQL test and G-1

**Status:** Open

**Location:** `docs/specs/schema.md` lines 261 and 285 (OI-S1); `docs/specs/standards-gaps.md` line 28 (G-1)

OI-S1 still asks for a PostgreSQL test in the MVP build. The plan left it on purpose, but nothing records that the PostgreSQL half now waits for Phase 7. G-1 does not note that the cut weakens the case for tenant columns.

**Recommendation.** Note both when OI-S1 and G-1 are next decided.

## 8. Carry-over items filed as "Not in this scope"

**Status:** Open

**Location:** `docs/specs/phase-4/web-interface-scope.md` NG-7 to NG-9

The scope conversion (plan `scope-template-check`, T-4) put the "carries over unchanged" items in the "Left out" table. For example, "`assess_helpers.py` unchanged" now reads as left out. The content is kept, but the meaning is inverted. The template has no carry-over section.

**Recommendation.** Move them to a constraints note or to the deliverables, in a docs plan. Consider a carry-over or constraints section for the scope template, in jig first.

## 9. Roadmap footer date

**Status:** Fixed

**Location:** `docs/development_roadmap.md`, last line

It still says `*Last updated: 2026-10-22*`.

**Resolution.** The roadmap footer is current (commit 2d1f986).

---

## What passed

- Task checks on the PR #78 tip: `PASS T-1` to `PASS T-8`. On `master`: T-1 and T-4 to T-9 pass; T-2 and T-3 fail for the reasons in #2 and #3.
- Approval hash: `verify_sha("phase4-descope")` passes.
- `poetry run pytest`: 39 passed (gates G-2 and G-3).
- T-1 to T-8 delivered what their rows say. ADR-0011 is Accepted, dated 2026-11-22, and indexed. The ADR-0006 and ADR-0007 amendments only add text. Only the 11 listed `docs/` files changed.
- The cut rule holds across `docs/` outside ADRs and check records. No unqualified mention of DigitalOcean, Spaces, `DATABASE_URL`, `boto3`, `psycopg` or `django-storages` remains.
- The spec brief, roadmap, design, architecture, standards and gaps agree: Phase 4 is the container, network runs and public mode with HTTPS. Phase 7 holds DigitalOcean, object storage and Postgres.
- Nothing was left without backing: INV-16 is deferred and outside the covered rows. The storage guard went with INV-14 (d) and is on the Phase 7 list. Evidence stays on `FileSystemStorage`, and INV-11 still holds. F-3 is n/a and G-17 was updated.
- Every item in the earlier review commits (03f9e6b, c95a769) is resolved in the current text.
- Open items 2 and 3 (HSTS, the `/healthz` redirect exemption) are recorded in INV-30 and design §10.
- The PR #81 conversion lost no content (see #8 for the one misfiled group).

## Release approval

This plan's scope was the old free-form summary, with no "Rows it covers" table, so there are no rows to compare. The consistency checks above stand in for that comparison.

Open items at release: #1 (needs the architect's confirmation below), #2, #4, #5, #7, #8, #9.

**T-9 manual acceptance of 2026-11-22 confirmed by:** the architect **Date:** 2026-12-05

**Approved for release by:** the architect **Date:** 2026-12-05
