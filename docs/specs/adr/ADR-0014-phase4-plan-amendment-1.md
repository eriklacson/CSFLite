# ADR-0014: Phase 4 Plan Amendment 1

## Status

Accepted

## Date

2026-12-25

## Context

The Phase 4 plan (`harness/plans/phase4-web-interface/`) was approved on 2026-12-23. Two of its
locked checks then could not pass for reasons outside the work:

- T-5's check required Django 5.2.18. The architect raised Django to 5.2.20 on 2026-12-23,
  because pip-audit found 11 known vulnerabilities in 5.2.18. T-5 was already done.
- T-18's check crashed on any input. A loop variable named `row` replaced the script's `row()`
  helper, so the G-15 check called a string. All of T-18's work was in place.

Process rule P-2 says an approved plan changes only in its status column. The project rules say a
check is never changed. No rule says how to amend an approved plan, and `approve.sh` refuses a plan
that already has an approval hash.

## Decision

The architect overrides the "never change a check" rule for this one amendment.

- The plan folder is copied to `harness/drafts/phase4-web-interface/`.
- The draft check expects Django 5.2.20 in T-5. In T-18 the variable is renamed `tool_row`.
- The draft plan updates T-5's text, lists this ADR among the files it changes, and gains an
  "Amendments" section.
- No task's scope changes. Every task status carries over unchanged. The gate file is unchanged.
- The architect copies the draft over the approved plan and check script, writes a new approval
  hash with `planlib.write_sha`, deletes the draft folder, and commits.

## Consequences

- T-5's check passes again. T-18 can be marked done, and T-19 can start.
- This sets no general rule. A process rule for amending approved plans (a proposed P-12 in
  `harness/rules.md`) and the `approve.sh` support for it are left to a separate scope.
- Until that scope ships, any further amendment needs its own ADR and the architect's override.
