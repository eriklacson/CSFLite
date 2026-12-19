# ADR-0012: Agent Tool Settings Follow Least Access

## Status

Accepted

## Date

2026-12-12

## Context

`.claude/settings.json` tells Claude Code what the agent may do without asking, and what it may
never do.

Claude Code checks file edits against `Edit(path)` rules only. The old settings used
`Write(path)` rules to protect secret files. Those rules matched nothing, so `.env*`, `*.key`,
`*.pem` and `*.secret` files were not protected. Plan `permission-rules` (#94) fixed this.

The allow list also held a bare `Edit` rule. It pre-approved every edit, anywhere, with no
prompt. The agent's work needs much less than that.

## Decision

**Only edits to `docs/` and `harness/drafts/` are pre-approved.** The allow list holds
`Edit(docs/**)` and `Edit(/harness/drafts/**)`. The bare `Edit` is removed. Any other edit asks
first.

**Edits to secret files are denied.** These are `.env*`, `*.key`, `*.pem` and `*.secret` files.
The deny list holds `Edit(.env*)`, `Edit(*.key)`, `Edit(*.pem)` and `Edit(*.secret)`. These match
at any depth in the repo.

**`.env.example` is the one exception.** `Edit(!.env.example)` comes right after `Edit(.env*)`.
A `!` rule lifts only the deny rules listed before it. No other `!` rule is allowed.

**Edits to approved plans are denied.** The deny list holds `Edit(/harness/plans/**)`.

**Every rule that names a path is an `Edit(path)` rule.** An Edit rule covers every tool that
edits files, Write included. `harness/loop/tests/test_settings.py` enforces this and every rule
above. CI runs it with the harness tests.

## Consequences

**Positive:**
- The file tools cannot edit secret files or approved plans.
- Edit access matches what the agent's work needs.
- A test fails if a later change weakens the rules.

**Negative / trade-offs:**
- The agent asks before any other edit, including code in `tools/`, tests and settings. This
  adds prompts.
- Shell commands are not covered. `Bash(python *)`, `Bash(npm *)`, `Bash(npx *)` and
  `Bash(poetry *)` still run without a prompt and can write any file. Narrowing them is a
  separate decision.
- A permission mode such as `acceptEdits` skips the prompts. The deny rules still apply.
- A leading `/` in a project rule means the folder Claude Code was started in, not always the
  repo root. Start Claude Code at the repo root.

## Alternatives Considered

**Keep the bare `Edit`.** Rejected. It pre-approves every edit, anywhere.

**Replace the bare `Edit` with `Edit(*)`.** Rejected. `Edit(*)` covers the repo only, but it
still pre-approves every edit in the repo.

**Deny `.env*` with no exception.** Rejected. It blocks keeping `.env.example` up to date.

## Relationship to other ADRs

- ADR-0010: CSFLite adopts the jig process. These rules come from jig scopes
  `02-permission-rules` and `03-settings-test`, carried over in plans `permission-rules` and
  `settings-test`.
