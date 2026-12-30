# ADR-0015: Phase 4 Plan Amendment 2

## Status

Accepted

## Date

2026-12-30

## Context

T-60's check runs the web tests by passing the folder `tests/web` to its `tests_pass` helper. The helper
accepts files only. So the check failed with `tests/web not found` while all web tests passed. T-60 could
never be marked done, and T-61 waits on T-60.

`harness/rules.md` still has no rule for amending an approved plan (see ADR-0014).

## Decision

The architect overrides the "never change a check" rule for this one amendment.

- In the check script, `tests_pass` accepts any path that exists, so a folder works.
- The check script and the plan list this ADR. The plan gains an "Amendment 2" note.
- No task's scope changes. Every task status carries over unchanged. The gate file is unchanged.

## Consequences

- T-60 and T-61 can be marked done.
- This sets no general rule. A further amendment needs its own ADR and the architect's override.
