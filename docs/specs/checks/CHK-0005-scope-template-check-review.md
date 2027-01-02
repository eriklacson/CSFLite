# CHK-0005: Scope Template Check Review

## Date

2026-11-28

## Scope

Plan `scope-template-check` (`harness/plans/scope-template-check/`), merged in PR #81: the scope validator `harness/loop/scope-check.sh` and its code in `harness/loop/planlib.py`, the scope gate in `approve.sh`, the 21 tests in `harness/loop/tests/test_scope_check.py`, the conversion of `docs/specs/phase-4/web-interface-scope.md` to the scope template, the pre-commit and CI wiring, and rule P-11.

Independent review by a second agent during the VERIFY stage, before the PR. Read-only on the real repo. Experiments ran in a throwaway copy.

## Findings

| # | Status | Finding |
|---|---|---|
| 1 | Fixed | `approve.sh` accepted the template itself as a plan's scope |
| 2 | Fixed | Escaped pipes were split as cell borders, which corrupted the T-2 record and let P-6 be bypassed |
| 3 | Fixed | A short table row skipped the "Checked by" check |
| 4 | Fixed | "Rows it covers" accepted an empty Row ID, a record outside the repo, and an ID found anywhere in the record |
| 5 | Fixed | `--all` skipped a plan with no scope file, and accepted a scope outside the repo |
| 6 | Fixed | The test file claimed more than the tests showed, and edge cases had no tests |
| 7 | Fixed | A criterion with only an ID counted toward P-5 |
| 8 | Fixed | Open items IDs had no prefix check |
| 9 | Fixed | A scope marked `draft` could be approved |
| 10 | Fixed | `AGENTS.md` said `scope-check.sh` makes sure every plan names a scope |
| 11 | Fixed | `standards.md` and `standards-gaps.md` cite the old Phase 4 scope headings |
| 12 | Accepted | Some "Why" cells and a header note in the converted scope were written by the implementer |

---

## 1. `approve.sh` accepted the template itself as a plan's scope

**Status:** Fixed

**Location:** `harness/loop/planlib.py`, `approve()`

The scope check skips the template on purpose. `approve()` reused that skip, so a plan with `scope_doc: docs/scopes/template.scope.md` was approved.

**Resolution.** Plan `scope-check-fixes` T-4 (PR #82): `approve()` refuses when the scope is the template.

## 2. Escaped pipes were split as cell borders

**Status:** Fixed

**Location:** `harness/loop/planlib.py`, `split_row`

`split_row` split on every `|`, including `\|`. The T-2 row of this plan contains `\|`, so `mark-done.sh` wrote `done` into its Round limit cell, and its Status cell stayed `todo`. The approval hash protected the wrong cell. The same split let `| SC-2 | a \| b | |` pass with an empty "Checked by" cell.

**Resolution.** Plan `scope-check-fixes` T-2 (PR #82): rows split only on unescaped pipes. T-6: this plan's T-2 row was corrected to Round limit `3`, Status `done`, and its approval hash rewritten once. The second review confirmed the new hash matches the content originally approved.

## 3. A short table row skipped the "Checked by" check

**Status:** Fixed

**Location:** `harness/loop/planlib.py`, `scope_problems`

**Reproduction:** `| SC-2 | It reads well |` (missing the last cell) passed.

**Resolution.** PR #82 T-3: a row whose cell count differs from its header fails (V-3).

## 4. "Rows it covers" holes

**Status:** Fixed

**Location:** `harness/loop/planlib.py`, V-7

An empty Row ID passed. A record outside the repo passed (`| /etc/passwd | root |`). A Row ID mentioned anywhere in the record counted.

**Resolution.** PR #82 T-3: empty IDs fail, records must be inside the repo, and the ID must be the first cell of a table row in the record.

## 5. `--all` skipped a plan with no scope file

**Status:** Fixed

**Location:** `harness/loop/planlib.py`, `all_scope_files`

**Resolution.** PR #82 T-3: `--all` fails on a scope outside the repo, and prints a warning for a plan whose `scope_doc` is not a file. Warning, not failure, is the architect's decision 3 of `scope-check-fixes`. `approve.sh` still refuses such a plan.

## 6. Test claims and gaps

**Status:** Fixed

**Location:** `harness/loop/tests/test_scope_check.py`

The docstring said the tests prove the template is the only source of the rules, but no test changed the template. Escaped pipes, short rows, empty Row IDs and the INV-1 vs INV-10 boundary had no tests.

**Resolution.** PR #82 T-1: 13 new tests, and the docstring corrected. See CHK-0006 #1 and #2 for two of them.

## 7. A criterion with only an ID counted toward P-5

**Status:** Fixed

**Resolution.** PR #82 T-3: only rows with their text cell filled count.

## 8. Open items IDs had no prefix check

**Status:** Fixed

**Resolution.** PR #82 T-3: the scope template's Open items table has an `OI-1` example row, so the prefix is checked like the other sections.

## 9. A scope marked `draft` could be approved

**Status:** Fixed

**Resolution.** Architect's decision 1 of `scope-check-fixes`. PR #82 T-4: approval requires `status: ready for plan`.

## 10. `AGENTS.md` overstated the check

**Status:** Fixed

**Resolution.** PR #82 T-5 reworded it. CHK-0006 #3 found the new wording still overstates one case.

## 11. Stale citations of the old Phase 4 scope headings

**Status:** Fixed

**Location:** `docs/specs/standards.md` CO-4 ("What carries over unchanged"), `docs/specs/standards-gaps.md` G-1 ("Out of scope") and G-3 ("In scope")

The content still exists, now in §3 to §5 of the converted scope, and its header note maps the old headings. The citations name headings that no longer exist.

**Options.** A docs plan that updates the citations to the new section and row IDs.

Tracked in eriklacson/CSFLite#75.

**Resolution.** Fixed by plan `fix-scope-citations` (PR #89). See CHK-0008.

## 12. Implementer-written wording in the converted scope

**Status:** Accepted

**Location:** `docs/specs/phase-4/web-interface-scope.md` §5 NG-2, NG-5, NG-6; the header note; `version: 0.2`

The source gave no reason for NG-5 and NG-6, so they say "Out of scope for Phase 4". NG-2 adds "Tenancy is a later phase (G-1)", which `AGENTS.md` and the gaps record already state. The review found none of it contradicts ADR-0011, the spec brief or `standards.md`.

---

## What passed

- Task checks: `PASS T-1` to `PASS T-6`, each exit 0, at review time and after the fixes.
- Gate: harness tests 21 passed, product suite 39 passed, golden pipeline 6 passed, Black, Ruff and Bandit clean, the `phase4-descope` cut rule `PASS T-9`, `scope-check.sh --all` pass.
- All 21 tests failed before the build (commit 3888d96), each for its named reason.
- Edge cases with no issue: CRLF line endings, `#` inside frontmatter values, trailing spaces on headings, the INV-1 vs INV-10 boundary, backticked Record cells, a scope path given from a subfolder, a missing file.
- `approve()` refuses before anything moves. The diff to `planlib.py` only added code. `mark-done` was unchanged.
- The converted scope keeps every original bullet. Its 48 Row IDs are all real rows in `standards.md`.
- The pre-commit hook and the two CI steps work. CI passed on PR #81, the harness steps' first run.

## Release approval

This plan had no scope file, by the architect's decision 1 (the last plan approved without one), so there are no covered rows to compare. Its criteria are the plan's own coverage table, and every task check passed.

Open items at release: #11 (stale citations), tracked in eriklacson/CSFLite#75.

**Approved for release by:** the architect **Date:** 2026-12-05
