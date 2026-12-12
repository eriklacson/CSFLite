# harness/

This folder holds the plans the agent works from, and the scripts that hold the agent to its checks. People write the spec, the records and the scopes in `docs/`. The agent turns one scope at a time into a plan here.

Every scope has its own folder, named with the scope's stub. All files for that scope live in it.

## Two folders, two permissions

| Folder | Who writes it | What it holds |
|---|---|---|
| `drafts/<stub>/` | The agent, during PLAN | A plan being drafted, with its check script and gate |
| `plans/<stub>/` | A person moves the scope's folder here at approval. After that only the harness scripts write here. | The approved plan and everything the loop produces for it |

Approval is a physical move of one folder. The architect runs:

```bash
harness/loop/approve.sh <stub>
```

It moves `drafts/<stub>/` to `plans/<stub>/`, sets the plan's front matter to `status: approved`, writes `<stub>.approved.sha` and sets `plans/CURRENT`. It checks everything before it moves anything, and refuses if `CURRENT` names another plan with open tasks. The architect then commits the result.

The agent can write to `drafts/` but not to `plans/`, so an approved plan cannot be quietly edited. The agent's tool settings block edits to `plans/` and every folder inside it.

The block is the rule `Edit(/harness/plans/**)`. A leading `/` in a project rule means the folder Claude Code was started in, not always the repo root. So start Claude Code at the repo root. An Edit rule covers every tool that edits files, Write included. It does not cover every shell command. A shell command can still write a file. The approval hash (`<stub>.approved.sha`, rule P-2) is the backstop: `mark-done.sh` refuses to run if anything but the status column changed. The hash covers the plan and the check script. It does not cover the gate file.

## File names

Every file here is named `<stub>.<type>.<extension>` and sits in the folder `<stub>/`. The stub is the stub of the scope the plan delivers. The file keeps the stub in its name, so it still says which scope it belongs to when opened on its own.

## Rules

`rules.md` lists the process rules in full, with how each will be checked. In short:

- An approved plan never changes, except its status column. Only `loop/mark-done.sh` writes status, and only after the task's check passes.
- A plan's tests never change after their hash is taken.
- The log only grows. New entries are added at the end.
- The agent never writes to `docs/` from here.
- To change scope, write a decision record and draft a new plan.
- Deleting `harness/` must leave a project that still builds. Nothing in the product depends on it.

## Layout

```
harness/
  rules.md                     the process rules every project follows
  drafts/
    02-billing/
      02-billing.plan.md       a plan being drafted
      02-billing.check.sh      its checks, drafted with it
      02-billing.gate.yaml     its system-wide checks, drafted with it
  plans/
    CURRENT                    the stub of the approved scope being worked on
    template.plan.md           starting point for a new plan
    01-login/
      01-login.plan.md         the approved plan: tasks in order, each with its check and status
      01-login.check.sh        the check for each task
      01-login.gate.yaml       system-wide checks, built from the build records
      01-login.approved.sha    hash of the plan and check script at approval, ignoring the status column
      01-login.tests.sha       hash of the plan's tests, taken after they first run and fail
      01-login.log.jsonl       one entry per round
  loop/
    approve.sh                 run by the architect: moves a draft to plans/, writes the approval hash, sets CURRENT
    mark-done.sh               runs a task's check and sets its status to done if it passes
    planlib.py                 shared logic for approve.sh and mark-done.sh
    stop-check.sh              run by the Stop hook; blocks the agent from stopping while a check fails
    gate.sh                    runs the system-wide checks
```

The tests themselves live in the project's own `tests/` folder, because they are part of the product. The check script names which tests prove each task.

## What exists today

| Path | Status |
|---|---|
| `rules.md` | The process rules every project follows. Not yet tied to checks. |
| `drafts/` | One folder per scope being drafted |
| `plans/template.plan.md` | In place |
| `plans/00-restructure.*` and `plans/CURRENT` | The jig repo only. The plan that set up this layout. Removed at its release approval. A project that copies jig in does not copy these. |
| `loop/approve.sh`, `loop/mark-done.sh` | Installed. See `loop/README.md`. |
| `loop/stop-check.sh`, `loop/gate.sh` | Not written yet. |
