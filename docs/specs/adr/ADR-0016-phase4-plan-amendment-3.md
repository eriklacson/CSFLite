# ADR-0016: Phase 4 Plan Amendment 3

## Status

Accepted

## Date

2027-01-02

## Context

Step 12 deletes the CLI. Two things stopped it from passing.

- T-84's name search matched `governance_check` inside `governance_checklist`. That name is in
  `tools/assess_helpers.py`, which CO-4 says must not change. So T-84 could never pass.
- `test_published_examples_match_recording` compared the files in `input/` and `output/` with the golden
  recordings. T-81 deletes those folders. The test is in the gate.

`harness/rules.md` still has no rule for amending an approved plan (see ADR-0014).

## Decision

The architect overrides the "never change a check" rule for this one amendment.

- T-84 searches for the whole word `governance_check`.
- The examples test is removed. The three other golden pipeline tests stay.
- The check script and the plan list this ADR. The plan gains an "Amendment 3" note.
- No task's scope changes. Every task status carries over unchanged. The gate file is unchanged.

## Consequences

- Step 12 can be marked done.
- `tests/fixtures/golden/README.md` no longer mentions the example copies.
- This sets no general rule. A further amendment needs its own ADR and the architect's override.
