---
doc: scope
scope: settings-test
spec_outcomes: []
status: ready for plan
version: 0.1
date: 2026-12-12
---

# Scope settings-test — Close the settings-test gaps and record least access as an ADR

> Plan `permission-rules` (eriklacson/CSFLite#94) made the file rules in `.claude/settings.json` work. Its independent review found that `harness/loop/tests/test_settings.py` misses some broken settings, and that two doc sentences say more than is true. jig fixed both in `03-settings-test` (eriklacson/jig#10). This scope carries that fix over.
> It also records the architect's least-access decision as an ADR, as `AGENTS.md` asks for significant decisions.
> The settings themselves are correct and do not change.
> Accepted by the architect in chat on 2026-12-12 (`status: ready for plan`). The agent ran `approve.sh` on their instruction.

## 1. What this scope delivers

The settings test matches jig's, the docs say exactly when an edit asks first and what a leading `/` means, and ADR-0012 records the least-access decision.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `harness/rules.md` | P-2 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | The test fails when any rule, in any list, starts its path with `!`, except `Edit(!.env.example)` in the deny list. For example `Edit(!**)` added to the deny list. | Plan check T-1 (mutation run) |
| SC-2 | The test fails on a `Glob(path)` or `Grep(path)` rule with a path other than `*`, in any list | Plan check T-1 (mutation run) |
| SC-3 | `harness/loop/tests/test_settings.py` is byte-identical to jig's at `7bdec6e`, passes on the current settings, and keeps the existing tests unchanged. `.claude/settings.json` does not change. | Plan checks T-1 to T-3 |
| SC-4 | `AGENTS.md` says edits outside `docs/` and drafts ask first only in the default permission mode, and says "Every rule there that names a path", not "Every file rule" | Plan check T-2 |
| SC-5 | `harness/README.md` says a leading `/` in a project rule means the folder Claude Code was started in | Plan check T-2 |
| SC-6 | `docs/specs/adr/ADR-0012-least-access-agent-settings.md` exists with the standard ADR sections and records the decision in plan section "ADR-0012 content". The ADR index in `docs/specs/adr/README.md` lists it. | Plan check T-3 |
| SC-7 | The ADR says what the architect decided and why | human |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Settings test | `harness/loop/tests/test_settings.py` copied from jig `7bdec6e`: adds `test_no_path_rules_for_glob_grep` and `test_only_env_example_exception` |
| D-2 | Corrected docs | The sentences in SC-4 and SC-5 |
| D-3 | ADR-0012 | `docs/specs/adr/ADR-0012-least-access-agent-settings.md` and its row in `docs/specs/adr/README.md` |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | Blocking a `defaultMode` such as `acceptEdits` or `bypassPermissions` | A new rule. The review rated it minor. The architect decides it separately. |
| NG-2 | Shell writes to secret files | `Bash(python *)` and similar still run without a prompt. Narrowing them is a separate scope. ADR-0012 records the gap. |
| NG-3 | Changing `.claude/settings.json` | The settings are correct. |
| NG-4 | Changing jig | Done in jig `03-settings-test`. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | Draft plan `phase4-web-interface` (from #92) is also waiting in `harness/drafts/` | Only one plan can be `CURRENT` at a time. Whichever is approved first must be finished before the other can be approved. | Nothing yet |
