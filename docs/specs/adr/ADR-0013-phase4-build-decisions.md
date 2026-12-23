# ADR-0013: Phase 4 Build Decisions

## Status

Accepted

## Date

2026-12-05

## Context

The Phase 4 plan (`harness/plans/phase4-web-interface/`) needs a few choices that no record made.
Where the Django code goes. Where web tests go. How the login ends. Which test tool runs Django.
Where the results summary figures are computed.

The architecture review of the draft plan (CHK-0010, findings F-8 to F-10) found that these
choices changed the records with only the plan as evidence. This ADR records them.

## Decision

**Layout.** Django code lives in `csflite/`. `csflite/` is the project package: settings, URLs,
WSGI. Apps sit inside it, starting with `csflite/assessments/`. `manage.py` sits at the repo
root. Test-only settings live in `csflite/settings_test.py`. Recorded in CO-2.

**Web test paths.** Web tests live in `tests/web/`. A web test whose file name would repeat an
existing test file is named `test_web_<stub>.py`. Recorded in CO-10.

**Scope SC-1 and SC-2.** Their test paths now point at `tests/web/`. SC-2 is proven by
`tests/web/test_web_golden_pipeline.py`. This changes where the criteria are checked, not the
criteria. `tests/test_golden_pipeline.py` stays: it tests the scoring code directly.

**`/logout`.** Public mode gets a `/logout` route: POST only, CSRF-protected. It ends the
session and redirects to `/login`. It is part of D-8, the public-mode login.

**`pytest-django`.** Web tests run Django through `pytest-django`, pinned to an exact version, as
a test-only dependency.

**`tools/report_helpers.py`.** Coverage %, coverage per CSF group and severity counts live in
`tools/report_helpers.py`. It sums raw, unformatted values from rows that `assess_helpers.py`
has already scored. It does not score, weight or round a response. That is reporting, not a
second scoring implementation, so CO-3 holds. CO-3 carries a note that says so.

## Consequences

**Positive:**
- Each choice has a record that later work can cite.
- CO-2 is no longer UNSPECIFIED.
- The summary figures sit in one tested module, not in templates.

**Negative / trade-offs:**
- Python naming rules beyond Black and Ruff are still open (G-8).
- `report_helpers.py` sits beside the scoring code. A reviewer must check that it only sums
  what `assess_helpers.py` returns.
