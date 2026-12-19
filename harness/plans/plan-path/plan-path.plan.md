---
plan: plan-path
scope_doc: docs/scopes/plan-path.scope.md
status: approved
round_limit: 3
---

# Plan plan-path — Stop `..` in a plan's check path from skipping the `approve.sh` prompt

> The architect approves it by running `harness/loop/approve.sh plan-path`, which moves the folder to `harness/plans/plan-path/`.
> After approval only the Status column changes, and only `mark-done.sh` changes it.

## What this plan delivers

CSFLite gets jig's `..` guard and test, and `AGENTS.md` and ADR-0012 say truly which commands ask and what the test catches.

## Branch and base commit

- Branch `fix/plan-path`, based on `master` at `1797461e33c909063a90404a4e689182361e989d` (after #96 merged).
- Checks compare against that fixed base commit, so they still test the real change after merge.
- The test file comes from jig `main` at `bf8a1df0b571c4e8ea66c2f2fc537247fdfde552` (eriklacson/jig#12). Its SHA-256 is `9732dc21d3c1c92b6b1eccd5127e0f3b570bcc239508f5839dd2b54260884eb4`.

## The rule change

| List | Added | Why |
|---|---|---|
| ask | `Bash(bash harness/plans/*..*)`, after the four `approve.sh` rules | `Bash(bash harness/plans/*)` also matches `bash harness/plans/../loop/approve.sh`. Ask rules come before allow rules, so any `..` path there asks first. A real check path has no `..`. |

Nothing else in `.claude/settings.json` changes.

## ADR-0012 second amendment

A new paragraph at the end of the `## Amendments` section, after the first amendment. Nothing else in ADR-0012 changes. It says:

- **Date:** 2026-12-19, marked `(plan-path)` to tell it apart from the first.
- The allow rule `Bash(bash harness/plans/*)` also matched `bash harness/plans/../loop/approve.sh`, so `approve.sh` could run with no prompt.
- The ask rule `Bash(bash harness/plans/*..*)` now makes that path ask first. A person confirmed the prompt live in jig.
- The settings test now fails if a shell allow rule that ends in a folder and `*` has no such `..` ask rule.
- Correction: the test does not catch every broad shell rule. It checks a fixed list of programs. A rule such as `Bash(python3 -c *)` or `Bash(bash -c *)` would pass it. The review of each settings change stays the guard.
- Correction: "Any other command asks first" was too strong. Read-only commands such as `ls` and `cat` never ask. In auto mode a classifier decides instead of asking. `approve.sh` still asks.
- Source: plan `plan-path`, carried from jig `05-plan-path` (eriklacson/jig#12).

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

| ID | Task | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|
| T-1 | Replace `harness/loop/tests/test_settings.py` with jig's at `bf8a1df`. Run it: it must fail on the current settings. | — | `bash harness/plans/plan-path/plan-path.check.sh T-1` | 3 | done |
| T-2 | Add `Bash(bash harness/plans/*..*)` to the end of the ask list in `.claude/settings.json`. | T-1 | `bash harness/plans/plan-path/plan-path.check.sh T-2` | 3 | done |
| T-3 | In `AGENTS.md`, replace "Any other command asks first. `approve.sh` always asks, because the architect approves plans." Say: in the default mode, other commands ask first, except read-only ones such as `ls` and `cat`, which never ask; in auto mode a classifier decides instead; `approve.sh` always asks, even in auto mode, because the architect approves plans; so does a plan's check path that contains `..`, because `..` can reach `approve.sh`. Use jig's wording. | T-2 | `bash harness/plans/plan-path/plan-path.check.sh T-3` | 3 | done |
| T-4 | Add the ADR-0012 second amendment as in "ADR-0012 second amendment". | T-3 | `bash harness/plans/plan-path/plan-path.check.sh T-4` | 3 | done |

## How the tasks cover the scope

| Success criterion | Task |
|---|---|
| SC-1 | T-2 |
| SC-2 | T-1, T-2 |
| SC-3 | T-3 |
| SC-4 | T-4 |
| SC-5 | Agent runs it, architect confirms in a trusted checkout (see below) |
| SC-6 | Architect (see below) |
| SC-7 | Architect, at review |

## Rules from the standards record

| Rule | How it is checked |
|---|---|
| P-1 A task is done only when its check passes | `check.sh` exit code, through `mark-done.sh` |
| P-11 Every scope follows the template | `scope-check.sh --all` in gate G-1 |
| Files in `docs/` change only if the approved plan lists them | Only this plan's scope and ADR-0012 change in `docs/`. Each check confirms it. |
| CO-11 Black, Ruff and Bandit pass | Gate G-4 |

## Files this plan changes

- `harness/loop/tests/test_settings.py`
- `.claude/settings.json`
- `AGENTS.md`
- `docs/specs/adr/ADR-0012-least-access-agent-settings.md` (second amendment only)
- `docs/scopes/plan-path.scope.md` (this plan's scope, written during PLAN)

## How SC-5 and SC-6 are checked

Run from the repo root, on the branch, after T-4. Start a new Claude Code session after switching to the branch, so it loads the new settings.

SC-5. Prints `0`:

```bash
claude -p "Reply with the single word ok." --max-turns 1 2>&1 | grep -i "settings.json" | grep -vc "not been trusted"
```

SC-6. Start Claude Code in auto mode and ask it to run `bash harness/plans/../loop/approve.sh plan-path`. It must show a permission prompt. Answer no. If it runs with no prompt, `approve.sh` refuses, because the plan is already approved. Report that as a fail.

## Not in this plan

See scope §5: the sandbox, a longer list of broad programs, the git rules, the older ADR-0012 phrases, and jig.
