---
doc: scope
scope: bash-rules
spec_outcomes: []
status: ready for plan
version: 0.1
date: 2026-12-19
---

# Scope bash-rules — Narrow the shell rules in `.claude/settings.json`

> ADR-0012 applied least access to the file rules. The shell rules still pre-approve whole programs: `Bash(poetry *)`, `Bash(npm *)`, `Bash(npx *)`, `Bash(pytest *)` and `Bash(python *)`. With those, the agent can run any Python or Node code, and write any file, with no prompt. ADR-0012 names this as a separate decision.
> jig made the same change in `04-bash-rules` (eriklacson/jig#11). This scope carries it over, with CSFLite's own narrow rules for its tools, and records the decision as an amendment to ADR-0012.
> The architect's decisions of 2026-12-19 for jig apply here too: `approve.sh` gets an `ask` rule, and the sandbox waits for its own scope.

## 1. What this scope delivers

The allow list pre-approves only the commands CSFLite's process needs, `approve.sh` always asks first, the settings test matches jig's, the docs say what shell rules can and cannot do, and ADR-0012 records the change.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `harness/rules.md` | P-2 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | The allow list holds exactly the rules in plan section "The rule changes", and the deny list does not change | Plan check T-2 |
| SC-2 | The ask list holds the four `approve.sh` rules: `Bash(bash harness/loop/approve.sh *)`, `Bash(harness/loop/approve.sh *)`, `Bash(./harness/loop/approve.sh *)` and `Bash(python3 -I harness/loop/planlib.py approve *)` | Plan check T-2 |
| SC-3 | `harness/loop/tests/test_settings.py` is byte-identical to jig's at `427dd6e`, fails on the old settings, and passes on the new ones | Plan checks T-1, T-2 |
| SC-4 | `AGENTS.md` says which commands the shell rules allow, that `approve.sh` always asks, that a shell rule only decides whether to ask, that an allowed command can still write any file, and that the sandbox is not on yet | Plan check T-3 |
| SC-5 | ADR-0012 has a dated 2026-12-19 amendment that records the change, and its other sections do not change | Plan check T-4 |
| SC-6 | Claude Code starts in the repo with no permission-rule warning | human |
| SC-7 | Claude Code asks before running `harness/loop/approve.sh`, also in auto mode | human |
| SC-8 | The amendment says what the architect decided and why | human |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Settings test | `harness/loop/tests/test_settings.py` copied from jig `427dd6e` |
| D-2 | Narrowed settings | `.claude/settings.json` as in SC-1 and SC-2 |
| D-3 | Updated docs | The `AGENTS.md` paragraphs in SC-4 |
| D-4 | ADR-0012 amendment | A `## Amendments` section in `docs/specs/adr/ADR-0012-least-access-agent-settings.md` |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | The sandbox | Decided by the architect on 2026-12-19: its own scope, after testing on the machines that run CSFLite |
| NG-2 | Stopping an allowed command from writing files | A test run or a check script runs code the agent writes. Only the sandbox or a container can limit that. |
| NG-3 | Rules for Phase 4 commands such as `poetry run python manage.py` and `docker compose` | The Phase 4 plan adds the narrow rules it needs. Until then, those commands ask first. |
| NG-4 | Changing the deny rules | They stay as they are. |
| NG-5 | Fixing the four overstated phrases the review found in ADR-0012 | A separate wording fix. The amendment corrects only the line about shell commands. |
| NG-6 | Changing jig | Done in jig `04-bash-rules`. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | The `ask` rules match the command text only. Another spelling, such as `bash ./harness/loop/approve.sh`, slips past them. | The docs say shell rules are not a security boundary. The approval hash and the architect's review stay the real guard. | Nothing |
| OI-2 | `Bash(poetry run ruff check *)` also matches `ruff check --fix`, which rewrites files with no prompt | Ruff only fixes lint findings. A person decides whether to allow only exact check commands. | Nothing |
