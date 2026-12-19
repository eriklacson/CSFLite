---
plan: bash-rules
scope_doc: docs/scopes/bash-rules.scope.md
status: approved
round_limit: 3
---

# Plan bash-rules — Narrow the shell rules in `.claude/settings.json`

> The architect approves it by running `harness/loop/approve.sh bash-rules`, which moves the folder to `harness/plans/bash-rules/`.
> After approval only the Status column changes, and only `mark-done.sh` changes it.

## What this plan delivers

The allow list pre-approves only the commands CSFLite's process needs, `approve.sh` always asks first, the settings test matches jig's, the docs say what shell rules can and cannot do, and ADR-0012 records the change.

## Branch and base commit

- Branch `fix/bash-rules`, based on `master` at `f95cbc2c11840ac05dc14a16f2a749a8652ec916` (after #95 merged).
- Checks compare against that fixed base commit, so they still test the real change after merge.
- The test file comes from jig `main` at `427dd6ee8c4ce30ddcedc816806266f317a25cb7` (eriklacson/jig#11). Its SHA-256 is `6bec28f05da9c99a81e1305952a6efc36bc8b806470de23ce1a9e93190981db5`.

## The rule changes

| List | Removed | Added | Why |
|---|---|---|---|
| allow | `Bash(poetry *)`, `Bash(npm *)`, `Bash(npx *)`, `Bash(pytest *)`, `Bash(python *)` | — | Each pre-approves a whole program, so any code runs with no prompt |
| allow | — | `Bash(poetry run pytest *)` | Product tests (gate G-3, CI) |
| allow | — | `Bash(poetry run python -m pytest *)` | Harness tests (gate G-2, CI) |
| allow | — | `Bash(poetry run black --check *)`, `Bash(poetry run ruff check *)`, `Bash(poetry run bandit *)` | The lint and security gate (G-4, CO-11). `black` without `--check` rewrites files, so it asks. |
| allow | — | `Bash(bash harness/loop/scope-check.sh *)`, `Bash(harness/loop/scope-check.sh *)` | The scope check, in both spellings |
| allow | — | `Bash(bash harness/loop/mark-done.sh *)`, `Bash(harness/loop/mark-done.sh *)` | Marking a task done, in both spellings |
| allow | — | `Bash(bash harness/plans/*)` | Running a plan's check script |
| ask | — | `Bash(bash harness/loop/approve.sh *)`, `Bash(harness/loop/approve.sh *)`, `Bash(./harness/loop/approve.sh *)`, `Bash(python3 -I harness/loop/planlib.py approve *)` | The architect approves plans. The last one is what `approve.sh` runs. |

`Read`, the two `Edit(...)` allow rules, the five git rules and every deny rule stay as they are, in the same order. The new allow rules go where the removed ones were. The `ask` list is new, between `allow` and `deny`.

Gate G-4 is one compound command. Per the docs, it runs without a prompt because each part is allowed.

## ADR-0012 amendment

A `## Amendments` section goes between Consequences and Alternatives Considered, as in ADR-0006 and ADR-0007. No other part of ADR-0012 changes. The amendment says:

- **Date:** 2026-12-19.
- The shell rules now follow least access too. The allow list no longer pre-approves whole programs: `Bash(poetry *)`, `Bash(npm *)`, `Bash(npx *)`, `Bash(pytest *)` and `Bash(python *)` are removed.
- It pre-approves only CSFLite's own commands: the test runs, the Black, Ruff and Bandit checks, `scope-check.sh`, `mark-done.sh`, a plan's check script, and five git commands. Any other command asks first.
- `approve.sh` always asks, because the architect approves plans.
- `harness/loop/tests/test_settings.py` enforces this.
- A shell rule only decides whether to ask. It does not limit what a command does. A test run or a check script can still write any file. The sandbox can limit that. It waits for its own decision, after testing on the machines that run CSFLite.
- This replaces the Consequences line that says `Bash(python *)` and similar rules still run without a prompt.
- Source: plan `bash-rules`, carried from jig `04-bash-rules` (eriklacson/jig#11).

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

| ID | Task | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|
| T-1 | Replace `harness/loop/tests/test_settings.py` with jig's at `427dd6e`. Run it: it must fail on the current settings. | — | `bash harness/plans/bash-rules/bash-rules.check.sh T-1` | 3 | done |
| T-2 | Change `.claude/settings.json` as in "The rule changes". | T-1 | `bash harness/plans/bash-rules/bash-rules.check.sh T-2` | 3 | done |
| T-3 | In `AGENTS.md`, after the paragraph on `Edit(path)` rules: the shell rules name only CSFLite's own commands (the test runs, the Black, Ruff and Bandit checks, `scope-check.sh`, `mark-done.sh`, a plan's check script and five git commands); any other command asks first; `approve.sh` always asks; a shell rule only decides whether to ask and does not limit what the command does, so an allowed command can still write any file; the sandbox can limit that and is not on yet. Use jig's wording where it fits. | T-2 | `bash harness/plans/bash-rules/bash-rules.check.sh T-3` | 3 | done |
| T-4 | Add the ADR-0012 amendment as in "ADR-0012 amendment". | T-3 | `bash harness/plans/bash-rules/bash-rules.check.sh T-4` | 3 | done |

## How the tasks cover the scope

| Success criterion | Task |
|---|---|
| SC-1 | T-2 |
| SC-2 | T-2 |
| SC-3 | T-1, T-2 |
| SC-4 | T-3 |
| SC-5 | T-4 |
| SC-6 | Agent runs it, architect confirms in a trusted checkout (see below) |
| SC-7 | Architect (see below) |
| SC-8 | Architect, at review |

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
- `docs/specs/adr/ADR-0012-least-access-agent-settings.md` (amendment only)
- `docs/scopes/bash-rules.scope.md` (this plan's scope, written during PLAN)

## How SC-6 and SC-7 are checked

Run from the repo root, on the branch, after T-4. Start a new Claude Code session after switching to the branch, so it loads the new settings.

SC-6. Prints `0`:

```bash
claude -p "Reply with the single word ok." --max-turns 1 2>&1 | grep -i "settings.json" | grep -vc "not been trusted"
```

SC-7. Start Claude Code in auto mode and ask it to run `harness/loop/approve.sh bash-rules`. It must show a permission prompt. Answer no.

## Not in this plan

See scope §5: the sandbox, limiting what allowed commands do, Phase 4 commands, the deny rules, the ADR-0012 wording fixes, and jig.
