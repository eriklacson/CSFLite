# CHK-0009: Scope Check Follow-up Review

## Date

2026-12-05

## Scope

Plan `scope-check-followup` (`harness/plans/scope-check-followup/`, scope `docs/scopes/scope-check-followup.scope.md`). It fixes the three open findings of CHK-0006: two tests that passed with their fix removed (#1, #2) and wording that overstated what `scope-check.sh --all` does (#3).

Independent review by a second agent during the VERIFY stage, before the PR. Read-only on the real repo. Mutation tests and wording runs ran in a throwaway clone.

## Findings

| # | Status | Finding |
|---|---|---|
| 1 | Fixed | `harness/loop/README.md` still said `--all` does not fail on a plan with no valid scope |
| 2 | Won't Fix | T-1's check fails if re-run after T-2 |
| 3 | Won't Fix | The mutation proof runs only inside T-1 and T-2, not every round |
| 4 | Accepted | The checks diff the whole tree against a fixed base, so they are one-shot |
| 5 | Accepted | The agent ran `mark-done.sh` after a Ruff failure in T-2 |

---

## 1. The loop README still said `--all` does not fail on a plan with no valid scope

**Status:** Fixed

**Location:** `harness/loop/README.md` line 62 (Known limits)

It contradicted the corrected `AGENTS.md` scopes row, rule P-11, and line 12 of the same README. A plan whose `scope_doc` is outside the repo, or whose scope fails the check, does fail. Verified with real runs.

The plan's check T-3 reads only `AGENTS.md` and `harness/rules.md`, and its old-wording pattern does not match this sentence. The scope said the loop README "was already accurate", after checking line 12 only. No other file had this sentence (searched).

**Resolution.** Commit e896177 rewrote the sentence: `--all` does not fail on a plan whose `scope_doc` is not a file, and does fail on a `scope_doc` outside the repo and on a scope that fails the check. Done by the agent on the architect's explicit instruction, outside the plan, and not verified by any task check, because the plan's checks are locked. Lint and the gate were clean before the commit.

## 2. T-1's check fails if re-run after T-2

**Status:** Won't Fix

**Location:** `harness/plans/scope-check-followup/scope-check-followup.check.sh`, `other_tests_unchanged` allowlist for T-1

**Reproduction:**

```
FAIL T-1: other tests changed: test_empty_row_id_fails
```

T-1's check allows only its own test to differ from the base. T-2 legitimately changes a second test, so T-1's check fails afterwards. `mark-done.sh` skips tasks already done, so nothing breaks. It only affects someone re-running T-1 later.

**Why it is not fixed.** The check is locked by the approval hash, and a check should not fail on a later task's legitimate work. The lesson is a check-design lesson for jig, not a fix for this plan.

**Lesson for jig.** A task's check should allow what later tasks change, or the gate should not re-run it. Tracked in eriklacson/jig#6.

## 3. The mutation proof runs only inside T-1 and T-2

**Status:** Won't Fix

**Location:** `harness/plans/scope-check-followup/scope-check-followup.gate.yaml`

The gate runs the harness tests, but not the mutation runs. If someone later weakens one of the two tests again, nothing runs the mutation proof to notice.

**Options.** Add a gate entry that runs the mutation part of T-1 and T-2 every round. Or accept that the proof is a one-time check at approval.

**Why it is not fixed here.** The gate and checks are locked by the approval hash, and gate.sh, which would run the gate every round, is not built yet. The architect decided on 2026-12-05 to treat this as a jig lesson, not a CSFLite fix.

**Lesson for jig.** A fix whose proof is a mutation run needs that run in the gate, or the proof lapses. Tracked in eriklacson/jig#6.

## 4. Whole-tree diff against a fixed base makes the checks one-shot

**Status:** Accepted

**Location:** `only_listed_changes` and `other_tests_unchanged` in the plan's check script

Both diff the whole tree against the pinned base commit (`3e8bbe3`, an ancestor of `master` after merge). Any later plan that touches `AGENTS.md`, `harness/rules.md` or the test file makes this plan's checks fail if they are re-run. That is acceptable if checks run once, at the task. The fixed base fixed CHK-0007 #2 (checks that tested nothing after merge); this is the price of it.

## 5. `mark-done.sh` run after a Ruff failure

**Status:** Accepted

**Location:** commit 2b4cb6e

In T-2, Ruff flagged `PT018` (two conditions in one `assert`), and the agent ran `mark-done.sh` in the same command, chained with `;`. T-2's check does not cover Ruff (it is in the gate), so it passed. The assert was split in the same commit, the gate was clean, and the commit message records the slip. For T-3 the agent ran lint first, separately.

---

## What passed

- Task checks: `PASS T-1` (when T-1 was marked), `PASS T-2`, `PASS T-3`, each through `mark-done.sh`.
- Mutation runs by the reviewer, each strengthened test failing only for the reason it names:

| Mutation | Result |
|---|---|
| Template refusal removed from `approve()` | `test_approve_refuses_template_scope` fails |
| Template refusal kept, message changed | fails |
| `if not row_id:` removed | `test_empty_row_id_fails` fails |
| Empty-ID check firing for every row | `test_good_scope_passes` and `test_approve_accepts_good_scope` fail |
| Status check removed | `test_approve_refuses_draft_scope` fails |
| Template refusal always fires | other approve tests fail |

- Test 1 cannot pass for the wrong reason: the replace string matches the template line, the template skips the V-checks once ready for plan, and "template itself" appears only at one place in `planlib.py`.
- Wording, run in a throwaway clone: a missing `scope_doc` gives `WARN` and exit 0; a `scope_doc` outside the repo gives `FAIL` and exit 1; a scope that fails the check gives `FAIL` and exit 1. `AGENTS.md`, P-11 and the README line 12 agree with the code.
- Gate: harness tests 34 passed, product suite 39 passed, golden pipeline 6 passed, Black, Ruff and Bandit clean, `scope-check.sh --all` exit 0 with the one expected warning. All five approval hashes verify.
- No code changed: `planlib.py` and the three shell scripts are identical to the base commit. The test-file diff touches only the two named tests.
- The checks use a fixed base commit and skip the plan's own scope, so neither lesson from CHK-0007 #2 and CHK-0008 #1 recurred.
- The real repo was left clean by the reviewer.

## Release approval

Rows the scope covers, compared with the build record `harness/rules.md`:

| Row | Scope expects | Record and code |
|---|---|---|
| P-11 | The wording says exactly when `--all` warns and when it fails | Done in `harness/rules.md`, `AGENTS.md`, and (follow-up, #1) `harness/loop/README.md`. Agrees with `planlib.py`. |

CHK-0006 #1, #2 and #3 are marked `Fixed` in that record.

Open items at release: none. #2 and #3 are jig lessons, tracked in eriklacson/jig#6.

**Approved for release by:** ________________ **Date:** ____________
