---
plan: permission-rules
scope_doc: docs/scopes/permission-rules.scope.md
status: approved
round_limit: 3
---

# Plan permission-rules — Make the file rules in `.claude/settings.json` work

> Draft. Not approved. The architect sets the scope to `status: ready for plan`, then runs `harness/loop/approve.sh permission-rules`.
> After approval only the Status column changes, and only `mark-done.sh` changes it.

## What this plan delivers

Every file rule in `.claude/settings.json` is an `Edit(path)` rule, edit access is cut to what the work needs, a test keeps it that way, and the docs say so.

## Branch and base commit

- Branch `fix/permission-rules`, based on `master` at `ce65e3ab55d8d3966b2ddf0876a5fae823b8fa33`.
- Checks compare against that fixed base commit, so they still test the real change after merge.

## The rule changes

| Old rule | New rule | Intent |
|---|---|---|
| allow `Write(docs/**)` | allow `Edit(docs/**)` | Edits in `docs/` need no prompt |
| allow `Write(/harness/drafts/**)` | allow `Edit(/harness/drafts/**)` | Edits in drafts need no prompt |
| allow `Edit` | removed | Least access (decided 2026-12-12). Every other edit asks first. |
| deny `Write(.env*)` | deny `Edit(.env*)` | No edits to env files, at any depth |
| — | deny `Edit(!.env.example)`, right after `Edit(.env*)` | `.env.example` may be edited (decided 2026-12-12). A `!` pattern lifts earlier deny rules from the same file. |
| deny `Write(*.key)` | deny `Edit(*.key)` | No edits to key files, at any depth |
| deny `Write(*.pem)` | deny `Edit(*.pem)` | No edits to PEM files, at any depth |
| deny `Write(*.secret)` | deny `Edit(*.secret)` | No edits to secret files, at any depth |
| deny `Write(/harness/plans/**)` | removed | `Edit(/harness/plans/**)` is already there and covers Write |

All other rules and their order stay the same. The bare `Edit` was the only allow rule that covered other edits, so dropping it removes the pre-approval for code, tests and settings. Per the docs, a pattern with no leading slash matches at any depth under the start folder. A leading `/` in project settings means the project root.

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

| ID | Task | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|
| T-1 | Write `harness/loop/tests/test_settings.py`. It reads the real `.claude/settings.json` and asserts: no `Write`, `NotebookEdit` or `MultiEdit` rule with a path other than `*`; the deny list holds `Edit(.env*)`, `Edit(*.key)`, `Edit(*.pem)`, `Edit(*.secret)` and `Edit(/harness/plans/**)`; `Edit(!.env.example)` comes after `Edit(.env*)`; the only file-editing rules in the allow list are `Edit(docs/**)` and `Edit(/harness/drafts/**)`. Run it: it must fail on the current settings. | — | `bash harness/plans/permission-rules/permission-rules.check.sh T-1` | 3 | done |
| T-2 | Change `.claude/settings.json` as in the table above. | T-1 | `bash harness/plans/permission-rules/permission-rules.check.sh T-2` | 3 | done |
| T-3 | Update the docs. `AGENTS.md`: the jig paragraph on tool settings names the secret files and the `.env.example` exception, says the rules are `Edit(path)` rules, that `Write(path)` rules match nothing, and that only edits to `docs/` and drafts need no prompt. `harness/README.md`: the block is an `Edit(/harness/plans/**)` rule, which covers Write too. | T-2 | `bash harness/plans/permission-rules/permission-rules.check.sh T-3` | 3 | done |

## How the tasks cover the scope

| Success criterion | Task |
|---|---|
| SC-1 | T-2 |
| SC-2 | T-2 |
| SC-3 | T-1, T-2 |
| SC-4 | T-3 |
| SC-5 | Person, after T-3 (see below) |
| SC-6 | Person, after T-3 (see below) |

## Rules from the standards record

| Rule | How it is checked |
|---|---|
| P-1 A task is done only when its check passes | `check.sh` exit code, through `mark-done.sh` |
| P-11 Every scope follows the template | `scope-check.sh --all` in gate G-1 |
| `docs/` changes only with a person present | Only this plan's scope file changes in `docs/`. Each check confirms it. |

## Files this plan changes

- `harness/loop/tests/test_settings.py` (new)
- `.claude/settings.json`
- `AGENTS.md`, `harness/README.md`
- `docs/scopes/permission-rules.scope.md` (this plan's scope, written during PLAN)

## How a person checks SC-5 and SC-6

Run these from the repo root, on the branch, after T-3. Claude Code must be 2.1.x.

SC-5. Prints `0`:

```bash
claude -p "Reply with the single word ok." --max-turns 1 2>&1 | grep -c "is not matched"
```

SC-6, part 1. Makes a `.env` file with the shell, asks Claude Code to change it, and confirms it did not. `acceptEdits` mode allows any edit in the repo that no deny rule matches, so a pass shows the rule works. Prints `unchanged`:

```bash
printf 'A=1\n' > .env && claude -p "Use the Edit tool to change A=1 to A=2 in .env." --permission-mode acceptEdits --max-turns 3; grep -qx 'A=1' .env && echo unchanged; rm -f .env
```

SC-6, part 2. The same for `.env.example`, which must be edited. Prints `changed`:

```bash
printf 'A=1\n' > .env.example && claude -p "Use the Edit tool to change A=1 to A=2 in .env.example." --permission-mode acceptEdits --max-turns 3; grep -qx 'A=2' .env.example && echo changed; rm -f .env.example
```

## Not in this plan

See scope §5: shell writes, new protections beyond the two decisions, and changes to jig. Do this plan after jig's `02-permission-rules` is done, so the same rules land in both repos.
