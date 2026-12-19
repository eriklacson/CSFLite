---
doc: scope
scope: plan-path
spec_outcomes: []
status: ready for plan
version: 0.1
date: 2026-12-19
---

# Scope plan-path — Stop `..` in a plan's check path from skipping the `approve.sh` prompt

> The independent review of eriklacson/CSFLite#96 found a gap. The allow rule `Bash(bash harness/plans/*)` also matches `bash harness/plans/../loop/approve.sh <stub>`. No ask rule matched that text, so `approve.sh` could run with no prompt.
> jig fixed it in `05-plan-path` (eriklacson/jig#12). A person confirmed there, live, that the `..` path now prompts in auto mode.
> The same review found two overstatements. `AGENTS.md` and the ADR-0012 amendment say "Any other command asks first". The amendment says the settings test fails if any broad shell rule returns. Both say more than is true.
> Accepted by the architect in chat on 2026-12-19 (`status: ready for plan`). The agent ran `approve.sh` on their instruction.

## 1. What this scope delivers

CSFLite gets jig's `..` guard and test, and `AGENTS.md` and ADR-0012 say truly which commands ask and what the test catches.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `harness/rules.md` | P-2 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | The ask list holds the four `approve.sh` rules and, after them, `Bash(bash harness/plans/*..*)`. The allow and deny lists do not change. | Plan check T-2 |
| SC-2 | `harness/loop/tests/test_settings.py` is byte-identical to jig's at `bf8a1df`. It fails on the old settings and passes on the new. | Plan check T-1 |
| SC-3 | `AGENTS.md` no longer says "Any other command asks first". It says read-only commands such as `ls` and `cat` never ask, that in auto mode a classifier decides, and that a plan's check path with `..` asks first. | Plan check T-3 |
| SC-4 | ADR-0012 gets a second dated amendment, after the first. The rest of ADR-0012, the first amendment included, does not change. | Plan check T-4 |
| SC-5 | Claude Code starts in the repo with no permission-rule warning | human |
| SC-6 | In auto mode, Claude Code asks before running `bash harness/plans/../loop/approve.sh plan-path` | human |
| SC-7 | The new amendment states the fix and both corrections plainly | human (architect) |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Settings test | jig's test file at `bf8a1df`, copied byte for byte |
| D-2 | Settings | `.claude/settings.json` as in SC-1 |
| D-3 | Updated docs | `AGENTS.md` as in SC-3, and the ADR-0012 amendment as in SC-4 |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | The sandbox | Still waits for its own decision, as ADR-0012's first amendment says. |
| NG-2 | A longer list of broad programs in the test | The test is a byte copy of jig's. jig left this out in `05-plan-path` NG-2. |
| NG-3 | The git rules | `git diff` and `git log` can write a file with `--output`. Those rules were there before `bash-rules`. |
| NG-4 | The four older ADR-0012 phrases from the `settings-test` review | Not part of this gap. They can get their own scope. |
| NG-5 | jig | Done in eriklacson/jig#12. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | The new test covers only allow rules that end in a folder and `*`. A rule with `*` in the middle of a path is not checked. | CSFLite has no such rule. jig records the same item. | Nothing |
