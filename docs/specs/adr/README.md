# Architecture Decision Records

One decision per file: `ADR-NNNN-subject-slug.md`. Numbers are assigned in order and never reused.

An ADR records a decision and why it was made. A check in `docs/specs/checks/` records what a review
found. A finding settled by a decision links to the ADR.

| ADR | Decision |
|---|---|
| [0001](ADR-0001-full-csf-crosswalk.md) | SOC 2 crosswalk maps to the full CSF 2.0 set |
| [0002](ADR-0002-fixed-25-subcategory-scope.md) | Scope fixed at 25 subcategories |
| [0003](ADR-0003-coverage-only-scoring.md) | Coverage-only scoring; severity from coverage alone |
| [0004](ADR-0004-single-reference-data-file.md) | `csf_lookup.csv` is the single reference file |
| [0005](ADR-0005-web-application-replaces-cli.md) | Web application replaces the CLI |
| [0006](ADR-0006-self-hosted-container-delivery.md) | Self-hosted container, portable not elastic |
| [0007](ADR-0007-operator-declared-public-mode.md) | Password required only when declared public |
| [0008](ADR-0008-supplements-collected-not-scored.md) | Supplements collected, not scored |
| [0009](ADR-0009-tenant-ready-data-model.md) | Single-tenant MVP on a tenant-ready data model |
| [0010](ADR-0010-adopt-jig-process.md) | Adopt the jig process; no ruleset; mapping only |
| [0011](ADR-0011-phase4-ships-container-only.md) | Phase 4 ships the container only; hosted profiles in Phase 7 |
| [0012](ADR-0012-least-access-agent-settings.md) | Agent tool settings follow least access |
| [0013](ADR-0013-phase4-build-decisions.md) | Phase 4 build decisions: layout, web tests, logout, report helpers |
| [0014](ADR-0014-phase4-plan-amendment-1.md) | Phase 4 plan amendment 1: T-5 Django version and T-18 check fix |
| [0015](ADR-0015-phase4-plan-amendment-2.md) | Phase 4 plan amendment 2: T-60 check accepts a test folder |
| [0016](ADR-0016-phase4-plan-amendment-3.md) | Phase 4 plan amendment 3: T-84 name search and the examples test |
| [0017](ADR-0017-phase4-plan-amendment-4.md) | Phase 4 plan amendment 4: the T-85 file list |
