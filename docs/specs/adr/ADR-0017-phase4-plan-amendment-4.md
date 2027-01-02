# ADR-0017: Phase 4 Plan Amendment 4

## Status

Accepted

## Date

2027-01-02

## Context

Step 13 rewrites the docs. T-85 could not pass. Its check allows only the files of tasks T-1, T-2, T-4,
T-5, T-18 and T-85 to differ from the approval commit. Steps 2 to 12 had already changed other planned
files, such as `AGENTS.md` (T-79) and `schema.md` (T-39). T-86 to T-90 depend on T-85.

`harness/rules.md` still has no rule for amending an approved plan (see ADR-0014).

## Decision

The architect overrides the "never change a check" rule for this one amendment.

- T-85's check allows every file in "Files this plan changes outside code", as T-90 does.
- The check script and the plan list this ADR. The plan gains an "Amendment 4" note.
- No task's scope changes. Every task status carries over unchanged. The gate file is unchanged.

## Consequences

- Step 13 can be marked done.
- This sets no general rule. A further amendment needs its own ADR and the architect's override.
