# LeanSecurity — CSFLite
## Project Specification Brief v2.0
**Status:** Phase 3 complete. The Phase 4 web application is built and replaces the CLI. Release approval is pending  
**Last updated:** January 2027

---

## 1. Overview

CSFLite is a governance assessment framework built on 25 curated NIST CSF 2.0 subcategories. It answers: "What essential cybersecurity controls should exist, and are they present?" It measures coverage — existence — before maturity. Not a compliance framework. Positioned as the Minimum Viable Control Framework.

Crosswalk reference documents for SOC 2, HIPAA, and SP 800-53 are provided as structured starting points for external assessment readiness. Scanning and other control enforcement are handled by external projects.

### Project Components

CSFLite is a framework with three layers:

- **The 25 curated NIST CSF 2.0 subcategories** — foundational to security posture, applicable across sectors, assessable with a simple yes/no, and clearly actionable when missing. Excluded controls reflect lower relative impact, not a neglected area. The cap at 25 is a deliberate, opinionated scope constraint that keeps the framework lean and avoids the scope creep that makes larger frameworks overwhelming for target organizations.
- **An assessment methodology** — a simple questionnaire and scoring rubric.
- **An application toolkit** — automates the assessment process. A web application that the operator runs in a container (§12).

---

## 2. Architecture Pattern

**Server-rendered web application in one container**

The operator runs the container. A browser talks to Django, and Django calls the scoring functions in process. Full design: `docs/specs/phase-4/phase-4-web-interface.md`.

### Layers

**Intake Layer**
Django forms and views. Takes responses, notes and evidence files from the questionnaire screens, or a checklist CSV from the import screen. Validates them and saves them. Never performs scoring, weighting, or output generation.

**Scoring Layer**
`tools/assess_helpers.py`. Joins the intake records against the CSF lookup reference data (`csf_lookup.csv`), applies weights, computes coverage scores, and classifies heatmap severity. Never reads raw input. It gets validated records from one shared module, `csflite/assessments/scoring.py`, which holds no scoring logic.

**Output Layer**
Renders the Results screen and writes the two CSV exports with `write_to_csv()`. Never performs scoring. `tools/report_helpers.py` totals rows that are already scored.

### Flow

```
Browser form, or CSV import
      │
      ▼
 Intake: validate and save
 (SQLite and evidence files)
      │
      ▼
 Scoring: join CSF
 lookup, apply weights,
 compute coverage
      │
      ▼
 Result snapshot (saved)
      │
      ▼
 Results screen and CSV exports
```

### Delivery Mode

Synchronous request and response. There is no event bus, queue, background job, or HTTP boundary between the web layer and the scoring functions.

---

## 3. Interface Contracts

All contracts are prescriptive they define what the schemas should be, not merely what they are today. Implementations that deviate from these contracts are bugs.

### Governance Checklist Input (CSV)

A filled-in checklist. Produced by the human operator, consumed by the import screen. The web questionnaire produces the same records.

| Field | Type | Required | Description |
|---|---|---|---|
| `csf_function` | `string` | Yes | CSF Function name: Govern, Identify, Protect, Detect, Respond, Recover |
| `csf_subcategory_id` | `string` | Yes | Canonical NIST CSF v2.0 subcategory ID (e.g., `GV.PO-01`, `PR.DS-02`). Must exist in `csf_lookup.csv` |
| `csf_subcategory_name` | `string` | Yes | Human-readable outcome description |
| `question` | `string` | No | Assessment question text (informational, not consumed by scoring) |
| `evidence` | `string` | No | Expected evidence types (informational, not consumed by scoring) |
| `notes` | `string` | No | Assessor notes (kept with the assessment record from Phase 4; not consumed by scoring or the CSV exports) |
| `response` | `string` | Yes | One of: `Yes`, `Partial`, `No`. Case-sensitive. |

### CSF Lookup Reference (CSV)

The single source of truth for the 25 subcategories — weights, remediation recommendations, and the questionnaire content (function, display name, question, evidence prompt). Produced by framework maintainer, consumed by all scoring functions and, in Phase 4, by the questionnaire view. Scoring functions use only `csf_subcategory_id`, `weight`, and `recommendation`; the remaining columns are questionnaire presentation data carried in the same file to keep the 25 subcategories in one place.

| Field | Type | Required | Description |
|---|---|---|---|
| `csf_subcategory_id` | `string` | Yes | Canonical subcategory ID. Primary key. |
| `csf_function` | `string` | Yes | CSF Function name: Govern, Identify, Protect, Detect, Respond, Recover |
| `csf_subcategory_name` | `string` | Yes | Human-readable display name, shown in the questionnaire and carried into scored output |
| `question` | `string` | Yes | Assessment question text (informational, not consumed by scoring) |
| `evidence` | `string` | Yes | Expected evidence types (informational, not consumed by scoring) |
| `weight` | `float` | Yes | Relative importance weight. Values: 1.0 (foundational), 1.2 (important), 1.5 (critical) |
| `recommendation` | `string` | Yes | Remediation guidance text for gaps in this subcategory |
| `csf_outcome` | `string` | Yes | Full NIST CSWP 29 outcome text, kept for traceability (not consumed by scoring or the questionnaire) |

### Governance Assessment Output (CSV)

Scored governance results. Produced by `generate_governance_assessement()`, consumed by heatmap generator and report tools.

| Field | Type | Description |
|---|---|---|
| `csf_subcategory_id` | `string` | Canonical subcategory ID |
| `csf_subcategory_name` | `string` | Human-readable outcome description |
| `response` | `string` | Original assessor response (Yes/Partial/No) |
| `score` | `float` | Normalized response: Yes=1.0, Partial=0.5, No=0.0 |
| `weight` | `float` | Subcategory weight from CSF lookup |
| `recommendation` | `string` | Remediation guidance from CSF lookup |
| `assessment_score` | `string` | Weighted score (score × weight), formatted to 2 decimal places |
| `gap_score` | `string` | Weighted gap (weight − assessment_score), formatted to 2 decimal places |

### Governance Heatmap Output (CSV)

Severity-classified gap prioritization. Produced by `generate_governance_heatmap()`, consumed by report tools and dashboards. Consumes the Governance Assessment Output above, requiring its `score` and `weight` fields.

| Field | Type | Description |
|---|---|---|
| `csf_subcategory_id` | `string` | Canonical subcategory ID |
| `name` | `string` | Human-readable subcategory name |
| `response` | `string` | Original assessor response |
| `severity` | `string` | One of: `none`, `medium`, `high`. Derived from coverage — see below |
| `gap_score` | `string` | Weighted gap, formatted to 2 decimal places |

Severity reflects coverage only. Weight is deliberately not a factor:

| Severity | Condition | Meaning |
|---|---|---|
| `none` | `score = 1` (Yes) | Control is covered. There is no gap, so there is no severity |
| `medium` | `score = 0.5` (Partial) | Control exists but is not fully in place |
| `high` | `score = 0` (No) | Control is absent |

Weight drives priority through `gap_score`, which is the sort key: among two absent subcategories,
the one weighted 1.5 sorts above the one weighted 1.0. Weight is not encoded in the severity label.
Banding severity on the weighted gap was tried and reverted — with weights spanning only 1.0 to 1.5
there is no room to separate the three coverage classes, and the attempt demoted real findings.


### Configuration (environment variables)

All configuration comes from the environment. There is no path configuration file. `.env.example` lists every variable, and design §9 describes each one.

| Variable | Required | Description |
|---|---|---|
| `CSFLITE_SECRET_KEY` | Yes | Django secret key. The app does not start without it |
| `CSFLITE_PUBLIC` | No | `true` when the app is reachable beyond the operator's machine. Turns on the login and HTTPS rules |
| `CSFLITE_PASSWORD` | When public | The one operator password |
| `CSFLITE_ALLOWED_HOSTS` | No | Host names the app answers to. Anything beyond `localhost` and `127.0.0.1` needs public mode |
| `CSFLITE_CSF_LOOKUP` | No | Path to `csf_lookup.csv`. Default: the file in the image |
| `CSFLITE_MEDIA_ROOT` | No | Folder for evidence files. Default: `/data/evidence` |
| `CSFLITE_DEBUG` | No | Off by default. Not allowed in public mode |
| `PORT` | No | Port the app listens on. Default: 8000 |

The SQLite file is at the fixed path `/data/csflite.db`.

### Design Rules

- All `csf_subcategory_id` values must be validated against NIST CSWP 29 before inclusion in any reference data file
- `csf_lookup.csv` is the single source of truth for subcategory weights — no tool hardcodes weights
- Response values in governance checklists must be exactly `Yes`, `Partial`, or `No` — case-sensitive, no synonyms
- All scored output fields that represent decimal values are formatted as strings with 2 decimal places (e.g., `"1.50"`)
- Severity is a function of coverage alone — an absent subcategory is `high` at every weight, and a covered one is `none`
- Weight affects priority only through `gap_score` ordering, never through the severity label
- Gap is computed from unformatted `score` and `weight`, never from the 2-decimal presentation strings
- Settings an operator can change come from environment variables, not from a configuration file

---

## 4. Component Registry

| Component | Source/Domain | Status |
|---|---|---|
| `csflite/` | Django web application: routes, forms, screens, models, login | Complete |
| `assess_helpers.py` | Shared scoring and heatmap functions | Complete |
| `report_helpers.py` | Coverage totals over already-scored rows | Complete |
| `global_helpers.py` | CSV and JSON writers | Complete |
| `Dockerfile`, `docker-compose.yml` | Container image and local profile | Complete |

---

## 5. Repository Structure

### `CSFLite`

```
CSFLite/
├── csflite/                        ← Django project package
│   ├── settings.py                 ← Settings, all from the environment
│   ├── urls.py                     ← Routes
│   └── assessments/                ← App: models, views, forms, templates, static files
├── manage.py
├── tools/                          ← Scoring and shared helpers
│   ├── assess_helpers.py           ← Scoring engine and heatmap functions
│   ├── report_helpers.py           ← Totals for the Results screen
│   └── global_helpers.py           ← CSV and JSON writers
├── tests/                          ← pytest tests
│   ├── test_*.py                   ← One per tools/ module, plus data and golden tests
│   ├── web/                        ← Web application tests
│   ├── container/smoke.py          ← Runs the built container
│   ├── ci/check_rules.py           ← Code rule checks
│   └── fixtures/                   ← Golden exports and the CSWP 29 ID list
├── data/
│   └── csf_lookup.csv              ← Single source of truth: weights, recommendations, questionnaire content
├── templates/                      ← CSV templates
│   ├── governance_checks_template.csv  ← 25-item checklist, the import format
│   ├── soc2-supplement-questionnaire.csv
│   └── hipaa-supplement-questionnaire.csv
├── docs/                           ← Documentation
│   ├── assessment_philosophy.md    ← Authoritative methodology (governs all decisions)
│   ├── development_roadmap.md      ← Phased deliverables and progress
│   ├── GETTING_STARTED.md          ← Running the app and the first assessment
│   ├── CONTRIBUTING.md             ← Contribution guidelines
│   ├── reference/                  ← Framework reference documents
│   ├── soc2/                       ← SOC 2 crosswalk and readiness templates
│   ├── hipaa/                      ← HIPAA crosswalk and readiness templates
│   ├── scopes/                     ← Scope template and scopes
│   └── specs/                      ← Spec brief, ADRs, Phase 4 design, standards, review records
├── harness/                        ← Process scripts, plans and reviewers
├── var/                            ← Organization data at run time (gitignored)
├── .github/workflows/              ← CI pipeline
├── Dockerfile
├── docker-compose.yml
├── .env.example                    ← Every environment variable the app reads
├── pyproject.toml                  ← Poetry project definition
├── .pre-commit-config.yaml         ← Pre-commit hook configuration
└── README.md
```

### Boundary Rules

- Scoring lives only in `tools/assess_helpers.py`. Views call it in process. There is no second implementation, including in JavaScript
- `tools/` holds the shared modules that `csflite/` calls
- `tests/` mirrors `tools/`: each `tools/x.py` has a `tests/test_x.py`. Web tests live in `tests/web/`
- `data/` files are reference data, not generated output. They are version-controlled and change only through deliberate maintainer action
- Organization data is stored under `/data` in the container (`./var` on the host), never under `data/`
- `docs/assessment_philosophy.md` is the authoritative methodology document — conflicts between it and any other documentation are resolved in its favor
- `templates/` holds the CSV templates — changes here affect the organization-facing assessment experience

---

## 6. Database Schema

SQLite, through the Django ORM, in one file at `/data/csflite.db`. Every schema change is a migration, and migrations run as their own command. Full schema: `docs/specs/schema.md`.

| Model | Holds |
|---|---|
| `Assessment` | One engagement: organization name, status, dates |
| `Response` | One answer and its notes per subcategory |
| `Evidence` | One uploaded file for a response |
| `Result` | A scored snapshot. Never updated |

Reference data is not stored in the database. Evidence files are on disk under `CSFLITE_MEDIA_ROOT`.

---

## 7. Hosting Stack

CSFLite ships as a container image that the operator runs on their own machine or in their own cloud account. CSFLite hosts nothing.

### Infrastructure Needs

| Need | Interface/Constraint | Notes |
|------|---------------------|-------|
| Container runtime | Docker with Compose | No host Python needed to run the app |
| Persistent storage | A volume mounted at `/data` | Holds the SQLite file and evidence |
| TLS proxy | Network runs only | Required in public mode. Operator supplies it |

### Deployment Profile — Local

| Need | Service | Notes |
|------|---------|-------|
| Runtime | `docker compose up`, one service | Published on `127.0.0.1` only. No login |

### Network Run

Supported, not provisioned. The operator runs the same image behind their TLS proxy with public mode on. Hosted profiles are Phase 7 (ADR-0011).

Because the operator owns the infrastructure, organization data never leaves an environment they control.

---


## 8. Reference Data

### What the Scoring Engine Uses

| Field | Used for |
|---|---|
| `csf_subcategory_id` | Join key — links governance responses to the framework |
| `weight` | Multiplier for coverage scoring (assessment_score = response_score × weight) |
| `recommendation` | Populated into assessment output for each subcategory with a gap |

The scoring engine does not hardcode control IDs, weights, or scoring rules. All scoring parameters are derived from `csf_lookup.csv` at runtime. `csf_lookup.csv` also carries the questionnaire content (`csf_function`, `csf_subcategory_name`, `question`, `evidence`) and the full CSWP 29 outcome text (`csf_outcome`) — none of it read by the scoring functions, kept in the same file so the 25 subcategories have one source of truth instead of three. Adding, removing, or reweighting a subcategory requires only changing this file (and the corresponding governance template row).

---

## 9. Proof-of-Concept — Build Status

CSFLite is its own proof-of-concept. There is no external organization for the framework itself — organization engagements are separate projects that consume CSFLite.

### CSFLite Framework — Milestones

| Phase | Milestone | Status |
|---|---|---|
| 1 | Framework Foundation — 25 subcategories, assessment philosophy, reference docs | Complete |
| 2 | Reference Data & Mappings — CSF lookup (heatmap lookup later merged into it) | Complete |
| 3 | Governance Assessment Pipeline — questionnaire → scored output → heatmap | Complete |
| 4 | Web Interface — web questionnaire and report, replaces the CLI | Built, release approval pending |
| 5 | Release Hardening — supplement tracks, CI fixes, documentation audit, v0.1.0 tag | Not started |
| 6 | Community & Iteration — external contributions, expanded mappings | Not started |

### Current Status

The web application runs end to end: questionnaire, evidence uploads, CSV import, results and CSV exports. The CLI is deleted. Release approval for Phase 4 is pending.

---

## 10. Key Design Decisions — Locked

Each row links to its ADR in `adr/`. Decisions made after this table was written are ADR-0004 (single reference file) and ADR-0007 (operator-declared public mode).

| Decision | Choice | Rationale | ADR |
|---|---|---|---|
| Scope limited to 25 subcategories | Fixed at 25, additions require a removal | Keeps framework lean and assessable by resource-constrained teams. Broader coverage available through later-stage maturity assessments. | [ADR-0002](adr/ADR-0002-fixed-25-subcategory-scope.md) |
| Coverage-only scoring | Yes/Partial/No (1.0/0.5/0.0) — no maturity levels | Small teams cannot defend nuanced maturity scores. Binary or near-binary answers are defensible and actionable. | [ADR-0003](adr/ADR-0003-coverage-only-scoring.md) |
| Evidence required for "Yes" | Assertions without evidence score Partial or No. Exception: backups (PR.DS-11), recovery (RC.RP-01) and the IR plan (RS.MA-01) need a successful test or exercise within 12 months for "Yes". | Prevents attestation theater. Most critical quality control mechanism. | [ADR-0003](adr/ADR-0003-coverage-only-scoring.md) |
| Compliance crosswalks as reference docs | Stored in `docs/reference/`, `docs/soc2/`, and `docs/hipaa/`, not as executable mappings | Crosswalks inform organization delivery projects but are not consumed by the scoring engine. CSFLite does not claim compliance. Crosswalks now cover SOC 2, HIPAA, and SP 800-53 Rev 5. | [ADR-0001](adr/ADR-0001-full-csf-crosswalk.md), [ADR-0008](adr/ADR-0008-supplements-collected-not-scored.md) |
| Assessment philosophy as authoritative | `assessment_philosophy.md` overrides all other docs on conflicts | Single source of truth for methodology prevents drift across documentation. | — (document precedence rule) |
| Web interface replaces the CLI | Phase 4 rewrite — CLI is retired, not kept alongside | One front end to maintain rather than two. The scoring core (`assess_helpers.py`) is I/O-free and carries over unchanged, so the rewrite is confined to intake and output. | [ADR-0005](adr/ADR-0005-web-application-replaces-cli.md) |
| Delivery model | Ships a container image, not a hosted service | The operator runs it on their own machine or in their own cloud account. CSFLite never holds organization data, which resolves the §7 local-first conflict rather than deferring it. | [ADR-0006](adr/ADR-0006-self-hosted-container-delivery.md) |
| Cloud-native scope | Portable and operable, not elastic | pandas import cost rules out scale-to-zero, and a single operator generates no load. Recorded so the application is not later "fixed" into a serverless deployment. | [ADR-0006](adr/ADR-0006-self-hosted-container-delivery.md) |
| Container is the only artifact | Including the local profile | One artifact and one set of instructions. Local runs and operator-deployed network runs use the same container, entrypoint, configuration model and storage: SQLite and evidence files under `/data`. Hosted profiles with object storage are Phase 7. | [ADR-0006](adr/ADR-0006-self-hosted-container-delivery.md), [ADR-0011](adr/ADR-0011-phase4-ships-container-only.md) |
| Pre-commit hooks + CI | Black, Ruff, Bandit, pytest | Enforces code quality without manual review overhead. Appropriate for solo developer workflow. | — (tooling) |
---

## 11. What This Project Does Not Own

- **Organization-specific assessment data** — CSFLite provides the framework; organization projects provide the questionnaire responses and deliverables.
- **SOC 2 / HIPAA / ISO 27001 readiness assessments** — these are organization delivery engagements that consume CSFLite. Compliance crosswalk reference documents and blank readiness templates live in CSFLite; completed gap analyses, organization workflows, and remediation roadmaps live in organization projects.
- **Tool integrations (OWASP ZAP, Graylog, TheHive, DefectDojo)** — planned integrations per the development roadmap are future scope. When built, they may live in CSFLite if they are framework-generic, or in separate projects if they are deployment-specific.
- **Unified governance dashboard** — longer-horizon milestone that would require a service model. Would need its own seed document.
- **Maturity assessment, risk quantification, continuous monitoring** — explicitly out of scope by design. CSFLite is Stage 1 (coverage). Later stages are separate projects.

---

## 12. Phase 4 Web Interface

The web application **replaces** the CLI. CSFLite is not operable through a command line tool. `governance_check.py` and `config/path_config.json` are deleted.

Carried over unchanged: the 25 curated subcategories, `csf_lookup.csv` as their single source of truth, the output contracts in §3, and `assess_helpers.py`.

CSFLite ships as a container image that the operator runs on their own machine or in their own cloud account. Phase 4 ships the local profile only. Network runs are supported, not provisioned: the operator brings a TLS proxy and a persistent volume, and public mode requires HTTPS. Hosted profiles, including the DigitalOcean proof of concept and AWS, Azure and GCP, are Phase 7 ([ADR-0011](adr/ADR-0011-phase4-ships-container-only.md)).

Phase 4 covers the core 25 only. The SOC 2 and HIPAA supplements arrive in Phase 5 as collected, unscored tracks, so the crosswalk decision in §10 and the boundary in §11 do not move.

**Full design:** `docs/specs/phase-4/phase-4-web-interface.md`. It owns the stack, data model, configuration, deployment profiles, container and routes. Where it disagrees with this brief, the brief wins.
