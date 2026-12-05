# CHK-0006: Scope Check Fixes Review

## Date

2026-11-30

## Scope

Plan `scope-check-fixes` (`harness/plans/scope-check-fixes/`, scope `docs/scopes/scope-check-fixes.scope.md`), merged in PR #82: the fixes for CHK-0005 #1 to #10, 13 new tests, the `OI-1` row in the scope template, the docs, and the one-off repair of plan `scope-template-check`'s T-2 record and approval hash.

Independent review by a second agent during the VERIFY stage, before the PR. Read-only on the real repo. Experiments, including mutation tests (removing each fix to see if its test fails), ran in a throwaway clone.

## Findings

| # | Status | Finding |
|---|---|---|
| 1 | Fixed | `test_approve_refuses_template_scope` still passes with the template refusal removed |
| 2 | Fixed | `test_empty_row_id_fails` still passes with the empty-ID check removed |
| 3 | Fixed | `AGENTS.md` and P-11 say `--all` only warns on a plan without a valid scope |
| 4 | Accepted | The plan says the architect does T-6; the agent did it on the architect's instruction |
| 5 | Open | Two backslashes before a pipe are read as an escaped pipe |
| 6 | Open | "Rows it covers" accepts an ID found only inside a code fence, or a header cell |
| 7 | Open | A table row after a blank line is never checked |
| 8 | Open | A deleted scope of an approved plan only gives a warning |

---

## 1. `test_approve_refuses_template_scope` passes with its fix removed

**Status:** Fixed

**Location:** `harness/loop/tests/test_scope_check.py`, `test_approve_refuses_template_scope`; `harness/loop/planlib.py`, the template refusal in `approve()`

The template has `status: draft`, so the status check refuses it first. The template refusal itself is never exercised. Verified by mutation.

**Recommendation.** Test with a copy of the template set to `ready for plan`, or assert the "template itself" message. Follow-up plan.

**Resolution.** Plan `scope-check-followup` T-1: the test sets the template's status to `ready for plan` first, so only the template refusal can refuse it, and asserts the "template itself" message. Confirmed by mutation runs (CHK-0009).

## 2. `test_empty_row_id_fails` passes with its fix removed

**Status:** Fixed

**Location:** `harness/loop/tests/test_scope_check.py`, `test_empty_row_id_fails`; `harness/loop/planlib.py`, V-7

The row regex rejects the empty ID anyway, because the fixture record has no row with an empty first cell. Verified by mutation.

**Recommendation.** Add a `| | x |` row to that test's record. Follow-up plan.

**Resolution.** Plan `scope-check-followup` T-2: the fixture record has a row with an empty first cell, so only the empty-ID check can reject it, and the test asserts the "empty Row ID" message. Confirmed by mutation runs (CHK-0009).

## 3. The `--all` wording overstates one case

**Status:** Fixed

**Location:** `AGENTS.md` (scopes row), `harness/rules.md` P-11

They say `--all` only warns about a plan without a valid scope. It warns only when the `scope_doc` is not a file. It fails on a scope outside the repo, and on a scope file that fails the check. `harness/loop/README.md` is accurate.

**Recommendation.** Say "warns about a plan whose `scope_doc` is not a file". Follow-up plan.

**Resolution.** Plan `scope-check-followup` T-3 reworded `AGENTS.md` and P-11. The independent review found the same overstatement in `harness/loop/README.md`, fixed in commit e896177 (CHK-0009 #1).

## 4. Who did T-6

**Status:** Accepted

**Location:** the plan's T-6 row; `docs/scopes/scope-check-fixes.scope.md` D-7 and NG-5

They say the architect does the repair. The agent did it, on the architect's explicit instruction. Commit 5a966b0 says so. The plan is locked, so the commit is the record.

## 5. Two backslashes before a pipe

**Status:** Open

**Location:** `harness/loop/planlib.py`, `UNESCAPED_PIPE_RE`

`\\|` is read as an escaped pipe. GitHub-flavoured Markdown reads that pipe as a cell border. No bypass found: every case either fails V-3 or V-5, or leaves text in "Checked by". Tracked in eriklacson/CSFLite#75.

## 6. Weak "Rows it covers" matches

**Status:** Open

An ID that appears only in a table inside a code fence passes, and so does a header cell such as `ID`. Similar to scope NG-3 (headings inside code fences). Tracked in eriklacson/CSFLite#75.

## 7. Rows after a blank line

**Status:** Open

A row separated from its table by a blank line is never checked. Markdown renders it as plain text, so it is not a real criterion, but it is silently ignored. Tracked in eriklacson/CSFLite#75.

## 8. A deleted scope only warns

**Status:** Open

If an approved plan's scope file is later deleted, `--all` warns and does not fail, by decision 3. CI does not catch the loss. Tracked in eriklacson/CSFLite#75.

---

## What passed

- Task checks: `PASS T-1` to `PASS T-6`, each exit 0.
- Gate: harness tests 34 passed, product suite 39 passed, golden pipeline 6 passed, Black, Ruff and Bandit clean, `scope-check.sh --all` exit 0 with the two expected warnings.
- Approval hashes of `phase4-descope`, `scope-template-check` and `scope-check-fixes` all verify.
- All ten CHK-0005 findings, and decision 3, confirmed fixed. Attempts to break each fix again failed: double backslashes, pipes in backticks, whitespace-only cells, `docs/../` paths, a symlink pointing outside the repo, regex characters in Row IDs, a trailing comment on `status`, empty Open items IDs.
- Mutation tests: removing each other fix makes its named test fail. 12 of the 13 new tests failed before the fixes (commit 2007634). The thirteenth guards behaviour that already worked.
- T-6: the diff touches only the last two cells of T-2's row and the plan line of the approval hash. The new hash is exactly what the fixed parser gives for the text originally approved.
- CI passed on PR #82.

## Release approval

Rows the scope covers, compared with the build record `harness/rules.md`:

| Row | Scope expects | Record and code |
|---|---|---|
| P-2 | Hash blanks the right cell | Installed. Parser fixed, one plan re-hashed. |
| P-5 | At least one deliverable and criterion with text | Installed. V-4 counts only rows with text. |
| P-6 | Every criterion has a filled "Checked by" | Installed. V-5, with escaped pipes and short rows handled. |
| P-11 | Every scope follows the template; approval enforces it | Installed. Wording overstates `--all` (#3). |

Open items at release: #1, #2 and #3 for a follow-up plan. #5 to #8 tracked in eriklacson/CSFLite#75.

**Approved for release by:** the architect **Date:** 2026-12-05
