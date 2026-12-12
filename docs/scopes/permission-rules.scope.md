---
doc: scope
scope: permission-rules
spec_outcomes: []
status: draft
version: 0.1
date: 2026-12-12
---

# Scope permission-rules — Make the file rules in `.claude/settings.json` work

> Claude Code checks file edits against `Edit(path)` rules only. A `Write(path)` rule is accepted but matches nothing (permissions docs, "Write(path), Glob(path), and Grep(path) rules don't match"). Claude Code 2.1.346 prints "is not matched by file permission checks" for each such rule at startup.
> CSFLite's deny list protects secret files with `Write(...)` rules only, so `.env*`, `*.key`, `*.pem` and `*.secret` are not protected. `harness/plans/` stays protected, because `Edit(/harness/plans/**)` is also there.
> Drafted by the agent. Not yet accepted.

## 1. What this scope delivers

Every file rule in `.claude/settings.json` is an `Edit(path)` rule with the same intent as before, a test keeps it that way, and the docs say so.

## 2. Rows it covers

| Record | Row ID |
|---|---|
| `harness/rules.md` | P-2 |

## 3. Success criteria

| ID | Criterion | Checked by |
|---|---|---|
| SC-1 | `.claude/settings.json` has no `Write(path)`, `NotebookEdit(path)` or `MultiEdit(path)` rule | Plan check T-2 |
| SC-2 | The deny list holds `Edit(.env*)`, `Edit(*.key)`, `Edit(*.pem)`, `Edit(*.secret)` and `Edit(/harness/plans/**)`. The allow list holds `Edit(docs/**)` and `Edit(/harness/drafts/**)`. Nothing else in the file changes. | Plan check T-2 |
| SC-3 | `harness/loop/tests/test_settings.py` fails on the old settings and passes on the new ones. CI runs it with the other harness tests. | Plan checks T-1, T-2 |
| SC-4 | `AGENTS.md` and `harness/README.md` say the file rules are `Edit(path)` rules and that `Write(path)` rules match nothing | Plan check T-3 |
| SC-5 | Claude Code starts in the repo with no "is not matched" warning | human |
| SC-6 | Claude Code is denied when asked to edit a `.env` file | human |

## 4. Deliverables

| ID | Deliverable | Description |
|---|---|---|
| D-1 | Settings test | `harness/loop/tests/test_settings.py`: no path rule for Write, NotebookEdit or MultiEdit, and the five deny rules above are present |
| D-2 | Fixed settings | `.claude/settings.json` with the `Write(...)` rules replaced by `Edit(...)` rules |
| D-3 | Updated docs | The two files in SC-4 |

## 5. Not in this scope

| ID | Left out | Why |
|---|---|---|
| NG-1 | Blocking shell writes to secret files | Edit deny rules also cover Bash redirects and file commands Claude Code can analyze, but not a script that opens files itself. That needs the sandbox, which is a separate decision. |
| NG-2 | New protections beyond the old rules | The intent of each rule stays the same. |
| NG-3 | Removing the two `Edit(...)` allow rules | See OI-1. |
| NG-4 | Changing jig | jig gets the same fix first, in its own scope `02-permission-rules`. This scope carries it over. |

## 6. Open items

| ID | Item | Why it is still open | What it blocks |
|---|---|---|---|
| OI-1 | The allow list also has a bare `Edit`, which already allows every edit. So `Edit(docs/**)` and `Edit(/harness/drafts/**)` add nothing. | Removing them changes the file's stated intent. A person decides. | Nothing. The plan keeps them as `Edit(...)` rules. |
| OI-2 | `Edit(.env*)` also blocks `.env.example`. jig's lean-security rule LS-14 expects a project to keep `.env.example` up to date. | The old rule had the same intent, but it never took effect, so no one hit this. A carve-out (`Edit(!.env.example)`) would change the intent. A person decides. | Nothing today. CSFLite has no `.env.example`. A later phase that adds one would hit it. |
