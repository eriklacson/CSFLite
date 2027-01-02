---
reviewed: plan stub phase4-web-interface (harness/drafts/phase4-web-interface/: phase4-web-interface.plan.md, phase4-web-interface.check.sh, phase4-web-interface.gate.yaml)
reviewer: architecture
verdict: findings
findings_count: 16
date: 2026-12-23
review_file: docs/specs/checks/CHK-0010-phase4-web-interface-plan-review.md
---

# Review: Phase 4 web interface draft plan

Verdict: findings. The most important one is that the plan merges public mode over plain HTTP (INV-30) and an unhardened container (INV-26) into the codebase for steps 2 to 11. No decision record allows this, and ADR-0011 rejected a plain-HTTP public mode by name.

## Summary

| ID | Kind | Severity | Status | Summary |
|---|---|---|---|---|
| F-1 | invariant_violation | block | Fixed | Public mode runs over plain HTTP from step 3 to step 12 (INV-30) |
| F-2 | invariant_violation | block | Fixed | The step 2 container is single-stage, runs as root, keeps Poetry and has no HEALTHCHECK until T-71 (INV-26) |
| F-3 | standard_violation | block | Fixed | Poetry is unpinned in the step 2 image and CI job. The osv-scanner and gitleaks versions are never pinned or checked (CO-12) |
| F-4 | standard_violation | block | Fixed | `mock.py` holds a second copy of the 25 subcategories in code, and it serves the prototype's wording for ID.AM-01 (CO-7, ADR-0004) |
| F-5 | missing_required_element | block | Fixed | No task builds the mechanisms for INV-17 on later routes, INV-22 Assessment to Result cascade, or the §4 log rules |
| F-6 | unstandardized_pattern | flag | Fixed | The copied prototype stylesheet loads Google Fonts, and the T-23 check locks that in |
| F-7 | standard_violation | flag | Fixed | A locked step 2 test conflicts with T-31. Several code tasks have no failing-tests-first step |
| F-8 | unstandardized_pattern | flag | Fixed | `tools/report_helpers.py` computes coverage outside `assess_helpers.py`. The CO-3 note rests only on plan decision 13 |
| F-9 | missing_required_element | flag | Fixed | New text for the standards record, design, scope and architecture record rests only on decisions written in the plan |
| F-10 | standard_violation | flag | Fixed | Scope SC-1 and SC-2 change with no decision record, against P-9. INV-9's mechanism is left stale |
| F-11 | unstandardized_pattern | flag | Fixed | Two open items, G-1 and CHK-0007 #4, are treated as settled without being raised |
| F-12 | missing_required_element | flag | Fixed | Decisions taken mid-plan have no task that records them. The G-10 recommendation conflicts with INV-15 and INV-17 |
| F-13 | standard_violation | flag | Fixed | Six tasks have no link in any coverage table (P-4) |
| F-14 | unstandardized_pattern | flag | Fixed | The check script repeats the `origin/master` merge-base pattern from open finding CHK-0007 #2 |
| F-15 | unstandardized_pattern | flag | Fixed | `csflite/settings_test.py` commits a dummy secret key. No rule covers placeholder secrets |
| F-16 | missing_required_element | flag | Fixed | Records that the plan's own work makes stale have no update task |

## Findings

### F-1 — invariant_violation — block

- Status: Fixed
- Location: plan "The approach in plain words", line 23; Step 3 (T-16 to T-22); T-69; decision 19 (line 48)
- Decision: build the public-mode login in step 3 without the HTTPS rules, and add those rules in step 12. Until then, public mode works over plain HTTP. Each step is its own pull request, and decision 19 says the branch carries on after each step's pull request is merged.
- Rule checked: INV-30 in `docs/specs/standards.md`. It says public mode **MUST** redirect HTTP to HTTPS, **MUST** set `Secure` cookies and **MUST** send HSTS. ADR-0011 lists "An escape hatch for public mode over plain HTTP" as rejected, because it "sends the password unencrypted". Design §10 says "Public mode over plain HTTP is not supported." No ADR allows the deferral. Decisions 1 to 23 do not mention it either; it appears only in the approach notes. "Nothing is released in between" is not a mechanism. Merged code on `master` would carry a public mode that sends the password and session cookie in clear for nine steps.
- Why it matters: an operator who runs `master` in public mode during steps 3 to 11 sends the password over plain HTTP. That is the exact case ADR-0011 rejected. There is a second effect. `test_login.py`, `test_logout.py` (T-16) and `smoke.py 3` (T-21) are written and locked before the redirect exists. Once T-69 lands, their public-mode requests over plain HTTP are likely to get a 301 instead of the behaviour they assert, unless they were written to send `X-Forwarded-Proto: https`.
- Recommendation: the architect decides between two options. Option 1: move T-68 and T-69 into step 3, so public mode never exists without HTTPS. Option 2: record the deferral in an ADR, and make the step 3 tests HTTPS-aware from the start.
- Resolution: Fixed in commit 57792d9. Architect decision, 2026-12-23.

### F-2 — invariant_violation — block

- Status: Fixed
- Location: plan line 22; T-12 (line 237); T-71 (line 296)
- Decision: step 2 ships a "simple" Dockerfile with one stage. Poetry installs the app in it, there is no non-root user and no `HEALTHCHECK`. T-71 hardens it in step 12.
- Rule checked: INV-26 in `docs/specs/standards.md`. The container **MUST** be multi-stage, **MUST** run as a non-root user, **MUST** leave Poetry out of the runtime layer, and `HEALTHCHECK` **MUST** target `/healthz`. Design §12 says the same. No decision record allows an interim container.
- Why it matters: if step pull requests merge, `master` ships a container that runs as root with the build tool inside it, for ten steps. An invariant has no "until later" clause.
- Recommendation: build the INV-26 shape in T-12. Only the CI guards and the HTTPS rules (see F-1) would then wait for step 12. Otherwise, the architect records the exception in an ADR.
- Resolution: Fixed in commit 57792d9. Architect decision, 2026-12-23.

### F-3 — standard_violation — block

- Status: Fixed
- Location: T-12 (line 237), T-14 (line 239), T-73 (line 298); check script T-12 (lines 386-394) and T-73 (lines 758-766)
- Decision: the step 2 image installs with Poetry and the step 2 CI job runs Poetry, with no pin. Poetry is pinned only at T-71 (image) and T-73 (CI). T-73 adds osv-scanner and gitleaks, but neither the task nor its check requires their versions to be pinned.
- Rule checked: CO-12 in `docs/specs/standards.md`: "Poetry and CI tools **MUST** be pinned, never `latest`." The existing unpinned Poetry in CI is already known (architecture OI-13). The plan adds two new unpinned uses and two new CI tools with no pin check.
- Why it matters: CO-12 exists so that the tool builds the same way twice. New jobs and images that ignore it widen a gap the records already track.
- Recommendation: pin Poetry in T-12 and T-14. Make T-73's check require exact versions for osv-scanner and gitleaks, and record those versions in `architecture.md` §3.
- Resolution: Fixed in commit 5c895fc. Architect decision, 2026-12-23.

### F-4 — standard_violation — block

- Status: Fixed
- Location: decision 23 (lines 52-60); "The mock pieces" (lines 62-80); T-24 (line 249); T-25 and T-26; check script T-24 (lines 459-470)
- Decision: `csflite/assessments/mock.py` holds `MOCK_QUESTIONS`, a literal copy of the prototype's 25 rows (function, ID, name, question, evidence prompt, weight). The Scope and section screens render from it in steps 4 and 5, until T-35. I compared the two files. Its ID.AM-01 question ("all hardware assets") differs from `csf_lookup.csv` ("all hardware/cloud assets").
- Rule checked: CO-7 in `docs/specs/standards.md`: reference data **MUST** be loaded once at boot from `CSFLITE_CSF_LOOKUP`. ADR-0004 makes `csf_lookup.csv` the single source of truth for question text, evidence prompts and weights. It rejected keeping duplicate copies, because they "drift". Decision 23 also says "where the prototype breaks a contract, the contract wins", yet the mock keeps the prototype's wording. `AGENTS.md` ("Never build anything the scope does not ask for") also applies: no scope deliverable asks for a mock layer.
- Why it matters: for two steps the app shows reference data from a second, drifted copy in code. This is the duplication ADR-0004 removed. It is merged even though it is deleted later.
- Recommendation: the architect decides between two options. Option 1: have the mock read its rows from `csf_lookup.csv` and keep only presentation content in `mock.py`. Option 2: record in an ADR that a temporary copy is allowed. Either way, settle the ID.AM-01 wording against "the contract wins".
- Resolution: Fixed in commit dea0ef0. Architect decision, 2026-12-23.

### F-5 — missing_required_element — block

- Status: Fixed
- Location: "Rules from the standards record" table (INV-17 and INV-22 rows, lines 378 and 384); Tasks
- Decision: login is tested in T-16, when only `/`, `/healthz`, `/login` and `/logout` exist. Results, sections, export, import and evidence delete are added later with no no-session test, except the evidence download (T-58). No task tests that deleting an Assessment deletes its Results. No task covers the two §4 log rules.
- Rule checked: INV-17 in `standards.md`. Every page **MUST** require a session in public mode. Its mechanism is "a test that each design §13 route refuses a request with no session". INV-22: deleting an Assessment **MUST** cascade to its Responses and Results. Its mechanism is "a delete test per relation". `standards.md` §4 has two approved rules. Logs **MUST NOT** contain secret values. Logs **MUST NOT** contain responses, notes, labels, organization names or original filenames, and the approved mechanism for that is a canary-marker test. T-9 sets up logging to stdout with neither.
- Why it matters: these are MUST rules. Their named mechanisms are left out of the plan that builds the code they protect.
- Recommendation: add the no-session test to each route task's failing tests, add an Assessment to Result cascade case to T-42 or T-44, and add the §4 canary-marker test. Or the architect explicitly defers them.
- Resolution: Fixed in commit eb5ecfd. Architect decision, 2026-12-23.

### F-6 — unstandardized_pattern — flag

- Status: Fixed
- Location: decision 23 (line 54); T-23 (line 248); check script T-23 (lines 449-450)
- Decision: the prototype stylesheet is copied unchanged. Its line 2 is `@import url('https://fonts.googleapis.com/css2?family=Barlow...')`. T-23's check requires a byte-for-byte match, so the import cannot be removed without failing the check.
- Rule checked: no rule covers third-party assets loaded by pages. `architecture.md` §2 ("Talks to") and TB-4 list no external service in Phase 4. ADR-0006 rests on organization data never leaving an environment the operator controls. This is a new external integration, and no record lists it.
- Why it matters: every page load, including in the local profile, makes the operator's browser call Google. It also breaks offline use. No record decides this.
- Recommendation: the architect decides whether pages may load third-party assets. If not, self-host the fonts or drop the import, and relax T-23's byte-identity check to fit. Either way, record the decision.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-7 — standard_violation — flag

- Status: Fixed
- Location: T-8 (line 233), T-31 (line 256), T-53 (line 278) and check script line 653; plan lines 80 and 220; T-3, T-7, T-72; `smoke.py` extended in each step
- Decision: (a) T-8 locks `tests/web/test_health.py`, which asserts that `/` shows the placeholder. T-31 then replaces the placeholder with the assessment list. T-53 runs all of `tests/web`, and T-76 runs the full suite, so that locked test fails and cannot be changed. (b) T-3 (`tests/test_csf_lookup_data.py`), T-7 (`tests/web/test_env_example.py`) and T-72 (`tests/ci/check_rules.py`) write their tests and make them pass in the same task. Only the mock tasks are raised as an exception (MOCK-1). (c) `tests/container/smoke.py` is changed in every step.
- Rule checked: `AGENTS.md` "Tasks": write the task's tests first, they must fail, and they are then locked. `AGENTS.md` "What you must never change": a test after its hash is taken. P-3 in `harness/rules.md` (unbuilt).
- Why it matters: (a) makes T-53 fail with no allowed fix. (b) and (c) skip the failing-first proof that the process relies on.
- Recommendation: rewrite the T-8 home-page assertion so it survives T-31, for example by having it assert only status 200. Add failing-tests steps for T-3, T-7 and T-72. Or have the architect accept those, and the per-step `smoke.py` growth, as named exceptions next to MOCK-1.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-8 — unstandardized_pattern — flag

- Status: Fixed
- Location: decision 13 (line 42); T-1; T-46 (line 271)
- Decision: a new `tools/report_helpers.py` computes coverage % (earned weight ÷ total weight), coverage per CSF group and severity counts. A note is added to CO-3 saying totals over scored rows are "reporting, not a second scoring implementation".
- Rule checked: CO-3 in `standards.md`: scoring **MUST** live only in `tools/assess_helpers.py`, with no second scoring implementation. No ADR draws the line between scoring and reporting. INV-5 requires computations from unformatted values. `assess_helpers.py` formats `assessment_score` as a 2-decimal string (line 117), and the plan does not say which values `report_helpers` sums.
- Why it matters: this narrows a MUST rule by adding a note, backed only by a plan decision. Weighted coverage is a new derived figure that the golden fixtures do not pin.
- Recommendation: the architect records the scoring/reporting line in an ADR. State whether `report_helpers` uses formatted or raw values.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-9 — missing_required_element — flag

- Status: Fixed
- Location: "Decisions taken" (lines 26-60); T-1, T-3, T-4
- Decision: T-1 writes new claims into `standards.md` (CO-2 layout, CO-10 web tests and naming, the CO-3 note), `standards-gaps.md` (G-8), the scope (SC-1, SC-2) and the design (§13 `/logout`, §14 import notes and names, §15 `input/` and `output/`). T-3 rewrites the INV-27 mechanism. T-4 adds `pytest-django`, a new dependency, to `architecture.md` §3. Their only backing is the plan's decision list. Decisions 18, 21 and 22 say "No ADR". `docs/specs/adr/` has no ADR for any of them.
- Rule checked: the reviewer's core rule says a change to a record must back every new claim with a written rule, a decision record or code. `AGENTS.md` APPROVE stage says the architect "records significant decisions as ADRs". The plan's decision list is not a decision record.
- Why it matters: once the plan is archived, the records cite rules that no ADR explains.
- Recommendation: the architect decides which decisions get an ADR. At least the layout (CO-2), `/logout` and the new `pytest-django` dependency seem to need one. For the rest, each new record text should cite the approved plan as its evidence.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-10 — standard_violation — flag

- Status: Fixed
- Location: decisions 3 and 18 (lines 32, 47); T-1
- Decision: change scope SC-1 and SC-2 to point at `tests/web/`. Decision 18 says "No decision record is needed." `standards.md` INV-9's mechanism cell still names `tests/test_golden_pipeline.py`, and no task updates it.
- Rule checked: P-9 in `harness/rules.md`: "Every scope change has an accepted decision record." (unbuilt)
- Why it matters: decision 18 contradicts a written process rule directly. INV-9 would then name a different test from the scope.
- Recommendation: write a short decision record for the scope edit, or the architect waives P-9 on the record. Add INV-9's mechanism to T-1.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-11 — unstandardized_pattern — flag

- Status: Fixed
- Location: "Not in this plan" (line 395); T-29 and T-38 ("no tenancy fields"); T-34, T-37, T-56, T-62
- Decision: (a) the model tests require no tenancy fields. (b) `CSFLITE_CSF_LOOKUP` and `CSFLITE_MEDIA_ROOT` are built as variables.
- Rule checked: (a) G-1 in `standards-gaps.md` is an open CONFLICT. `schema.md` M-2 to M-5 and ADR-0009 still require `organization_id`, composite keys and a seeded Organization row. The models would disagree with the schema record. (b) CHK-0007 #4 is Open: whether these two variables become fixed paths is unanswered. Neither item appears in the plan's open-items table.
- Why it matters: the plan settles two open items silently. Per the core rule, a choice is never made silently.
- Recommendation: add both to the open-items table, before step 5 for G-1 and before step 6 for CHK-0007 #4. Resolving G-1 means amending ADR-0009 and `schema.md`, or revisiting the direction.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-12 — missing_required_element — flag

- Status: Fixed
- Location: "Open items for the architect" (lines 404-431); "Files this plan changes outside code" (lines 82-97)
- Decision: many gaps are to be "settled before the step it blocks": G-10, OI-3 to OI-6, F-12, G-22, G-12, G-18, G-3, G-19, G-2, G-11, G-17 and OI-13. Tests are then written against those decisions. No task records them in `standards.md` or `standards-gaps.md`. Those files may change only in T-1 to T-3, T-79 and T-83. The G-10 recommendation is to skip the login for `/healthz` and "always allow the loopback names". That conflicts with INV-17's approved clause ("`/login` is the only route exempt") and with INV-15 (**MUST** 400 for a `Host` not in `CSFLITE_ALLOWED_HOSTS`).
- Rule checked: `AGENTS.md`: "Do not invent a rule for an open gap." The standards record says it is authoritative for the system's rules. INV-15 and INV-17 in `standards.md`.
- Why it matters: the locked tests would encode rules that no record holds. If the G-10 recommendation is accepted as written, a MUST invariant is broken unless INV-15 and INV-17 are amended.
- Recommendation: add a recording task (standards row plus gap status) before each blocked step, and list those files for those tasks. Note on G-10 that INV-15 and INV-17 must be amended.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-13 — standard_violation — flag

- Status: Fixed
- Location: "How the tasks cover the scope" and "Rules from the standards record"
- Decision: T-5, T-68, T-70, T-81, T-82 and T-84 appear in no coverage or rules table. T-70 builds F-4, which is not in the rules table.
- Rule checked: P-4 in `harness/rules.md`: every task links to the scope criteria it covers and to its tests (unbuilt).
- Why it matters: the coverage tables are meant to account for every task.
- Recommendation: add the links. For example, T-68 and T-70 to F-4 or INV-30, T-5 to CO-2, T-81 and T-82 to D-11 or a docs row, and T-84 to the docs list.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-14 — unstandardized_pattern — flag

- Status: Fixed
- Location: check script `base()` and `changed_docs()` (lines 95-109); `gate-docs` (lines 283-285); T-79 and T-84 (lines 822, 859-861); decision 19
- Decision: the docs checks diff against `git merge-base HEAD origin/master`, while each step's pull request is merged and the branch carries on.
- Rule checked: no rule covers this. CHK-0007 #2 is an Open finding about exactly this pattern: checks against `origin/master` cannot be re-run after merge, and can pass while testing nothing.
- Why it matters: after the first merge, T-84 ("only the listed files changed") sees only changes since the last merge, not the whole plan.
- Recommendation: pin the base commit at approval, as CHK-0007 #2 recommends, or have the architect accept the gap.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

### F-15 — unstandardized_pattern — flag

- Status: Fixed
- Location: decision 7 (line 36); T-6
- Decision: commit `csflite/settings_test.py` with a literal dummy secret key.
- Rule checked: INV-18 in `standards.md`: secret values **MUST** come only from the environment, with Ruff `S105` and gitleaks over full history (T-73) as mechanisms. No rule covers placeholder secrets in test settings.
- Why it matters: the gitleaks job added in T-73, or Ruff S105, may flag the literal. A pattern for test secrets would then be set by precedent.
- Recommendation: the architect decides whether test settings set the key through the environment (for example in pytest config) or carry a marked placeholder with a scanner allowlist entry. Record the choice.
- Resolution: Fixed in commit 2906147. Architect decision, 2026-12-23.

### F-16 — missing_required_element — flag

- Status: Fixed
- Location: T-12, T-72, T-73, T-83
- Decision: the plan's work makes record text stale with no task to update it.
  - T-72 adds Ruff `TID251` banned-api rules. CO-11 and the `AGENTS.md` Commands section still say Ruff selects `E, F, B, I, S, PT`. T-82 rewrites only the Architecture section.
  - T-12 builds the image. The `architecture.md` §3 container row stays UNVERIFIED ("confirm the tag when first built").
  - T-73 pins Poetry in CI. The `architecture.md` CI row ("Poetry is not pinned") and OI-13 stay as they are.
  - T-73 installs gitleaks. G-15 and roadmap TD-3 stay open.
  - T-83 changes install statuses. `standards.md` §7 counts are not updated.
- Rule checked: the reviewer's source-code rule says that where a record and the code disagree, it is a finding. `AGENTS.md` says new debt is tracked in the roadmap's table.
- Why it matters: after the plan, the records would describe a stack that differs from the repository.
- Recommendation: add these updates to T-73 or T-83, and list `AGENTS.md` Commands and, if the architect agrees, `docs/development_roadmap.md`.
- Resolution: Fixed in commit 5d24685. Architect decision, 2026-12-23.

## What was checked

- Plan structure against `harness/plans/template.plan.md`. The front matter, the `scope_doc` and `status: draft` are present. The plan has no forbidden status note. Passed.
- P-10 file names (`<stub>.plan.md`, `<stub>.check.sh`, `<stub>.gate.yaml`). Passed.
- P-11: the scope is `docs/specs/phase-4/web-interface-scope.md`, with `doc: scope` and `status: ready for plan`. Passed.
- Scope §2 rows: every CO and INV row the scope lists appears in the plan's rules table. INV-16 is excluded per ADR-0011. Passed.
- Scope SC-1 to SC-6 and D-1 to D-11 each map to at least one task. Passed. The SC-1 test tool is raised as an open item.
- CO-1, CO-4 (baseline diff in T-2, T-78 and gate G-5), CO-5, CO-6 (sort and lookup names in T-45), CO-8, CO-9, CO-13 (`write_to_csv()` to a temporary file, per design §8), CO-14, CO-15, CO-16 (no prototype JavaScript, no `package.json`), CO-17, CO-18, CO-19 (ban, then removal after the CLI) and CO-20. Passed.
- INV-1 to INV-4, INV-6 to INV-14, INV-19 to INV-21, INV-23, INV-25, INV-27 to INV-29: each has a task and a test. Passed, except as noted in F-5 and F-12.
- Design §15 order: T-75 depends on the three parity tests and T-74. `tests/test_golden_pipeline.py` imports only `tools.assess_helpers` and `tools.global_helpers`, so it survives the CLI deletion as decision 3 says. Passed.
- Design §13 routes and the §6 three screens. Passed, apart from `/logout` (F-9).
- The prototype claim: I compared `CORE` in `CSFLite Assessment.dc.html` with `data/csf_lookup.csv`. They match in every ID, name, evidence prompt and weight, and only ID.AM-01's question differs. The `CORE` literal is JSON-compatible, so T-24's parse can work. Verified.
- The `input/` and `output/` folders and `config/path_config.json` exist, so T-75 has real targets. Verified.
- The gate commands match the `AGENTS.md` Black, Ruff, Bandit and pytest commands. Passed.
- NG-1 to NG-6 (supplements, tenancy, hosted profiles, API, JavaScript framework) are respected. Passed, except G-1 (F-11).
- ADR-0004, ADR-0006, ADR-0011, `architecture.md` §2 to §8, `schema.md` (M-2 to M-5), `standards-gaps.md`, `harness/rules.md`, `BRANCHING.md` (one plan, one branch: passed), and CHK-0007's open findings.
- Not verified: that `20299b4` is the last commit to change `tools/assess_helpers.py` (G-9). This reviewer had no git access.
