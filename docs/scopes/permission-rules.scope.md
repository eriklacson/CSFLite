---
doc: scope
scope: permission-rules
spec_outcomes: []
status: ready for plan
version: 0.1
date: 2026-12-12
---

# Scope permission-rules — Make the file rules in `.claude/settings.json` work

> Claude Code checks file edits against `Edit(path)` rules only. A `Write(path)` rule is accepted but matches nothing (permissions docs, "Write(path), Glob(path), and Grep(path) rules don't match"). Claude Code 2.1.346 prints "is not matched by file permission checks" for each such rule at startup.
> CSFLite's deny list protects secret files with `Write(...)` rules only, so `.env*`, `*.key`, `*.pem` and `*.secret` are not protected. `harness/plans/` stays protected, because `Edit(/harness/plans/**)` is also there.
> Two decisions by a person on 2026-12-12: apply least access, so the bare `Edit` allow rule goes and only edits to `docs/` and drafts are pre-approved; and let `.env.example` be edited.
> Drafted by the agent. Accepted by the architect in chat on 2026-12-12 (`status: ready for plan`). The agent ran `approve.sh` on their explicit instruction.

## 1. What this scope delivers

Every file rule in `.claude/settings.json` is an `Edit(path)` rule, edit access is cut to what the work needs, a test keeps it that way, and the docs say so.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `harness/rules.md` | P-2 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | `.claude/settings.json` has no `Write(path)`, `NotebookEdit(path)` or `MultiEdit(path)` rule | Plan check T-2 |
| SC-2 | The deny list holds `Edit(.env*)`, then `Edit(!.env.example)`, then `Edit(*.key)`, `Edit(*.pem)`, `Edit(*.secret)` and `Edit(/harness/plans/**)`. The only file rules in the allow list are `Edit(docs/**)` and `Edit(/harness/drafts/**)`: the bare `Edit` is gone. Nothing else in the file changes. | Plan check T-2 |
| SC-3 | `harness/loop/tests/test_settings.py` fails on the old settings and passes on the new ones. CI runs it with the other harness tests. | Plan checks T-1, T-2 |
| SC-4 | `AGENTS.md` and `harness/README.md` say the file rules are `Edit(path)` rules, that `Write(path)` rules match nothing, and that `.env.example` is the one env file the agent may edit | Plan check T-3 |
| SC-5 | Claude Code starts in the repo with no "is not matched" warning | human |
| SC-6 | Claude Code is denied when asked to edit a `.env` file, and is not denied when asked to edit `.env.example` | human |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Settings test | `harness/loop/tests/test_settings.py`: no path rule for Write, NotebookEdit or MultiEdit; the deny rules and the `.env.example` exception above are present, in order; the allow list grants no file edits beyond `docs/` and drafts |
| D-2 | Fixed settings | `.claude/settings.json` with `Edit(...)` rules in place of the `Write(...)` rules, the `.env.example` exception, and no bare `Edit` allow rule |
| D-3 | Updated docs | The two files in SC-4 |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | Blocking shell writes to secret files | Edit deny rules also cover Bash redirects and file commands Claude Code can analyze, but not a script that opens files itself. That needs the sandbox, which is a separate decision. |
| NG-2 | New protections beyond SC-2 | The two decisions above are the only changes of intent. |
| NG-3 | Changing jig | jig gets the same fix first, in its own scope `02-permission-rules`. This scope carries it over. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | Agents now get a permission prompt for any edit outside `docs/` and `harness/drafts/`, such as code in `tools/`, tests and settings | This is the intended cost of least access. If prompts get in the way, the architect can add more scoped `Edit(...)` allow rules later. | Nothing |
