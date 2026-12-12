---
plan: settings-test
scope_doc: docs/scopes/settings-test.scope.md
status: approved
round_limit: 3
---

# Plan settings-test — Close the settings-test gaps and record least access as an ADR

> The architect approves it by running `harness/loop/approve.sh settings-test`, which moves the folder to `harness/plans/settings-test/`.
> After approval only the Status column changes, and only `mark-done.sh` changes it.

## What this plan delivers

The settings test matches jig's, the docs say exactly when an edit asks first and what a leading `/` means, and ADR-0012 records the least-access decision.

## Branch and base commit

- Branch `fix/settings-test`, based on `master` at `d7a0463270756c5af203d171cac2be3b47ca9c14` (after #92, #93 and #94 merged).
- Checks compare against that fixed base commit, so they still test the real change after merge.
- The test file comes from jig `main` at `7bdec6e156dfb3b1626f7092bfc73dcb7461564a` (eriklacson/jig#10). Its SHA-256 is `515c7fb624251de3e43309ac26e717fff220f557a6608d9c1330b1cd1fde3ef4`. The check compares against that hash, so it needs no copy of jig.

## Why the new tests are proved by mutation

The current settings are correct, so the new tests pass on them from the start. The check runs them against broken copies of the settings in a temporary folder instead:

- With the current settings, the new test file passes.
- With each broken copy (for example `Edit(!**)` added to the deny list), the new test file fails.
- With `Edit(!**)` or `Glob(docs/**)`, the test file at the base commit passes. This shows the gap was real.

The real repo is never touched by the mutation.

## ADR-0012 content

File `docs/specs/adr/ADR-0012-least-access-agent-settings.md`, in the format of ADR-0011: Status, Date, Context, Decision, Consequences, Alternatives Considered, Relationship to other ADRs.

- **Title:** Agent tool settings follow least access.
- **Status:** Accepted. **Date:** 2026-12-12.
- **Context:** Claude Code checks file edits against `Edit(path)` rules only. The old `Write(path)` rules matched nothing, so secret files were not protected (plan `permission-rules`, #94). The allow list also held a bare `Edit`, which pre-approved every edit, anywhere.
- **Decision:**
  - Only edits to `docs/` and `harness/drafts/` are pre-approved: `Edit(docs/**)` and `Edit(/harness/drafts/**)`. The bare `Edit` is removed.
  - Edits to secret files are denied: `.env*`, `*.key`, `*.pem`, `*.secret`. `.env.example` is the one exception: `Edit(!.env.example)`, listed right after `Edit(.env*)`.
  - Edits to approved plans are denied: `Edit(/harness/plans/**)`.
  - Every rule that names a path is an `Edit(path)` rule. `harness/loop/tests/test_settings.py` enforces this and the rules above.
- **Consequences, positive:** secret files and approved plans are protected from the file tools. Edit access matches what the agent's work needs.
- **Consequences, negative:**
  - The agent asks before any other edit, including code in `tools/`, tests and settings.
  - Shell commands are not covered. `Bash(python *)`, `Bash(npm *)`, `Bash(npx *)` and `Bash(poetry *)` still run without a prompt and can write any file.
  - A permission mode such as `acceptEdits` skips the prompts. Deny rules still apply.
  - A leading `/` means the folder Claude Code was started in. Start it at the repo root.
- **Alternatives considered:**
  - Keep the bare `Edit`. Rejected: it pre-approves every edit, anywhere.
  - Replace it with `Edit(*)`, which covers the repo only. Rejected: it still pre-approves every edit in the repo.
  - Deny `.env*` with no exception. Rejected: it blocks keeping `.env.example` up to date.
- **Relationship to other ADRs:** ADR-0010 (adopt jig). The rules come from jig `02-permission-rules` and `03-settings-test`.

The ADR index in `docs/specs/adr/README.md` gets the row `| [0012](ADR-0012-least-access-agent-settings.md) | Agent tool settings follow least access |`.

## Tasks

Do the tasks in order. A task starts only when every task it depends on is `done`.

| ID | Task | Depends on | Check | Round limit | Status |
|---|---|---|---|---|---|
| T-1 | Replace `harness/loop/tests/test_settings.py` with jig's at `7bdec6e`. It adds `test_no_path_rules_for_glob_grep` and `test_only_env_example_exception` and leaves the existing tests unchanged. | — | `bash harness/plans/settings-test/settings-test.check.sh T-1` | 3 | done |
| T-2 | In `AGENTS.md`, say edits outside `docs/` and drafts ask first only in the default permission mode, and write "Every rule there that names a path" in place of "Every file rule there". Name `Glob(path)` and `Grep(path)` beside `Write(path)`. In `harness/README.md`, add that a leading `/` in a project rule means the folder Claude Code was started in, so start it at the repo root. Use jig's wording. | T-1 | `bash harness/plans/settings-test/settings-test.check.sh T-2` | 3 | done |
| T-3 | Write ADR-0012 as in "ADR-0012 content" above, and add its row to the ADR index. | T-2 | `bash harness/plans/settings-test/settings-test.check.sh T-3` | 3 | done |

## How the tasks cover the scope

| Success criterion | Task |
|---|---|
| SC-1 | T-1 |
| SC-2 | T-1 |
| SC-3 | T-1, T-2, T-3 |
| SC-4 | T-2 |
| SC-5 | T-2 |
| SC-6 | T-3 |
| SC-7 | The architect, at review |

## Rules from the standards record

| Rule | How it is checked |
|---|---|
| P-1 A task is done only when its check passes | `check.sh` exit code, through `mark-done.sh` |
| P-11 Every scope follows the template | `scope-check.sh --all` in gate G-1 |
| Files in `docs/` change only if the approved plan lists them | Only this plan's scope, ADR-0012 and the ADR index change in `docs/`. Each check confirms it. |
| CO-11 Black, Ruff and Bandit pass | Gate G-4 |

## Files this plan changes

- `harness/loop/tests/test_settings.py`
- `AGENTS.md`, `harness/README.md`
- `docs/specs/adr/ADR-0012-least-access-agent-settings.md` (new), `docs/specs/adr/README.md`
- `docs/scopes/settings-test.scope.md` (this plan's scope, written during PLAN)

`.claude/settings.json` does not change.

## Not in this plan

See scope §5: `defaultMode`, shell writes, settings changes, and jig.
