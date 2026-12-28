# Process rules

These rules govern the jig process itself: how specs, scopes, plans and tasks are written and closed. They apply to every project, whatever its ruleset.

Rules about the software being built live in the project's ruleset, in `rulesets/<name>/rules.md`. A project with no ruleset keeps them in its own standards record. Either way, they are never repeated here. This split is why each project needs only one ruleset.

P-1 and P-2 are tied to `harness/loop/mark-done.sh` and are `installed`. P-5, P-6 and P-11 are tied to `harness/loop/scope-check.sh`, which `approve.sh`, pre-commit and CI run, and are `installed`. The rest are not tied to a working check yet, so they are `unbuilt`.

| ID | Rule | How it will be checked | Enforced at | Install status | Was |
|---|---|---|---|---|---|
| P-1 | A task is done only when its check passes. | `mark-done.sh` reruns the check and writes `done` only on exit code 0. | Every task | installed | neutral N-1 |
| P-2 | An approved plan changes only in its status column. | `mark-done.sh` compares the plan and check script with `<stub>.approved.sha` before writing. | Every task | installed | — |
| P-3 | A task's tests do not change after their hash is taken. | `stop-check.sh` compares the tests with `<stub>.tests.sha` every round. | Every round | unbuilt | — |
| P-4 | Every task links to the scope criteria it covers and to its tests. | Plan approval fails if a task has no link in the plan's coverage table. | Plan approval | unbuilt | neutral N-3 |
| P-5 | Every scope has at least one deliverable and one success criterion. | `scope-check.sh` (V-4) fails a scope missing either, counting only rows whose text cell is filled in. `approve.sh` then refuses the plan. | Plan approval, pre-commit, CI | installed | neutral N-5 |
| P-6 | Every success criterion can be checked by a command, or is marked `human`. | `scope-check.sh` (V-5) fails a criterion with an empty "Checked by" cell. `approve.sh` then refuses the plan. | Plan approval, pre-commit, CI | installed | lean-security LS-6 |
| P-7 | Every constraint is specific enough to enforce. | A person judges it at plan approval. No command can check this. | Plan approval | unbuilt | lean-security LS-7 |
| P-8 | Every outcome in the spec is covered by at least one scope, or listed as deferred. | A check over the spec and `docs/scopes/` fails on any uncovered outcome. | Plan approval | unbuilt | neutral N-7 |
| P-9 | Every scope change has an accepted decision record. | Release approval is blocked if the scope differs from the plan with no record. | Release approval | unbuilt | neutral N-4 |
| P-10 | Every file the process produces is named `<stub>.<type>.<extension>`, with lowercase stubs. The project name is the spec's stub. In a repo that already had documents, this applies only to new process files. Existing files keep their names, and `AGENTS.md` maps them. | A name check over `docs/`, `harness/drafts/` and `harness/plans/`. | Every round | unbuilt | neutral N-6 |
| P-11 | Every scope file follows `docs/scopes/template.scope.md`: its frontmatter keys, its six sections in order, its table columns and its ID prefixes. Every plan names such a file as its `scope_doc`. | `scope-check.sh` reads the rules from the template itself (V-1 to V-3, V-6, V-7). `approve.sh` refuses a plan whose scope is missing, outside the repo, the template itself, fails the check, or is not marked `status: ready for plan`. Pre-commit and CI run `scope-check.sh --all`, which warns, without failing, about a plan whose `scope_doc` is not a file, and fails on a scope outside the repo or one that fails the check. | Plan approval, pre-commit, CI | installed | — |
| P-12 | Each step of a plan gets an architecture review before it is done. The review is saved as a record, and the architect decides each finding before the step's pull request is merged. | A person checks that the step has a review record and that every finding has a decision. | Step end | unbuilt | — |

## Why these live in the harness

The harness enforces rules but does not define what good software is. These rules don't describe the software. They describe jig's own documents and steps, which the harness already owns. If they lived in a ruleset, every ruleset would need a copy, and the copies would drift.
