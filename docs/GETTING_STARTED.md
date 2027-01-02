# Getting Started with CSFLite

This guide takes you from a fresh clone to your first coverage result.

CSFLite is a web application that you run yourself, in a container.

---

## What You Need

| Software | Purpose |
|----------|---------|
| Git | Get the code |
| Docker with Compose | Run the application |

You do not need Python on your machine. Any Linux, macOS, or Windows with WSL2 works.

---

## Run CSFLite on Your Machine

### Step 1: Get the code

```bash
git clone https://github.com/eriklacson/CSFLite.git
cd CSFLite
```

### Step 2: Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and set `CSFLITE_SECRET_KEY` to a long random value. This command makes one:

```bash
openssl rand -hex 32
```

Leave the other lines empty. Do not commit `.env`.

### Step 3: Create the data folder

```bash
mkdir -p var
```

On Linux, the application runs as user 10001 and must be able to write to this folder:

```bash
sudo chown 10001:10001 var
```

### Step 4: Create the database

This is the migrate step. It creates the database tables.

```bash
docker compose run --rm csflite python manage.py migrate
```

The first run builds the image, so it takes a few minutes.

### Step 5: Start the application

```bash
docker compose up -d
```

Open <http://localhost:8000>. There is no login on your own machine.

To use another port, set `PORT` in `.env`.

### Stop and start

```bash
docker compose down
docker compose up -d
```

Your data stays in `./var`.

---

## Your First Assessment

CSFLite answers one question: **do your core cybersecurity capabilities exist at all?** This is a coverage assessment, not a maturity model.

### Step 1: Start

Click **Start a new assessment**. Enter the organization name and click **Begin assessment**.

### Step 2: Answer the questions

There is one screen for each CSF Function, with 25 questions in total.

| Response | Meaning | Score |
|----------|---------|-------|
| **Yes** | Capability exists, is intentional, and you have evidence | 1.0 |
| **Partial** | Some elements exist, or evidence is missing, or it covers only part of the scope | 0.5 |
| **No** | Capability does not exist, or nothing can be shown | 0.0 |

A "Yes" needs evidence. For backups, recovery procedures and the incident response plan, that evidence must include a successful test or exercise from the last 12 months.

Each question shows the evidence that would support a "Yes". You can add notes and attach files. Attached files do not change the score.

Allowed file types are `pdf`, `png`, `jpg`, `jpeg`, `docx`, `xlsx`, `pptx`, `csv` and `txt`. Each file can be up to 25 MB.

### Step 3: Read the results

On the last screen, click **View results**. The Results screen shows:

- Weighted coverage as a percentage
- How many gaps are high, medium or none
- Coverage for each CSF Function
- A gap heatmap, where darker means a larger weighted gap

### Step 4: Export

Click the export buttons to download two files.

| File | What it holds |
|------|---------------|
| `governance_assessment.csv` | Each answer with its weight, score, gap and recommendation |
| `governance_heatmap.csv` | Each subcategory with its severity and gap |

The exports do not include notes or evidence files.

### Step 5: Address gaps

Each row in `governance_assessment.csv` has a `recommendation`. For step-by-step guidance, see [`docs/reference/manual_remediation.md`](reference/manual_remediation.md).

### Import a checklist instead

If you already filled in a checklist CSV, click **Import a CSV**. The format is [`templates/governance_checks_template.csv`](../templates/governance_checks_template.csv). All 25 rows must be answered `Yes`, `Partial` or `No`.

---

## Run CSFLite on a Network

Only do this if other machines need to reach the application. You provide the server, the TLS proxy and the backups. CSFLite ships no template for this.

### What you need

- A TLS proxy in front of the container. The proxy handles HTTPS.
- A disk that survives restarts, for `./var`.

### Settings

Set these in `.env`:

```
CSFLITE_PUBLIC=true
CSFLITE_PASSWORD=a-long-password-of-your-own
CSFLITE_ALLOWED_HOSTS=csflite.example.com
```

Then restart:

```bash
docker compose up -d
```

### Proxy rules

- Send requests to port 8000. The shipped `docker-compose.yml` publishes it on `127.0.0.1` only, so run the proxy on the same machine or change the port mapping.
- Keep the original `Host` header.
- Set `X-Forwarded-Proto: https`.
- Do not let anyone reach the container without going through the proxy.

In public mode every page needs the password. Plain HTTP is redirected to HTTPS.

---

## Back Up and Upgrade

**Back up** the whole `./var` folder. Stop the application first. The folder holds confidential data.

**Upgrade:**

```bash
git pull
docker compose build
docker compose run --rm csflite python manage.py migrate
docker compose up -d
```

---

## Interpreting Your Assessment

### What Scores Mean

CSFLite scores represent **coverage**, not maturity or risk.

- A score of 80% means: "the responses earn 80% of the total weight."
- It does **not** mean: "80% of cybersecurity risks are mitigated."

### Priority Framework

1. **High severity gaps** (absent controls) in GOVERN subcategories — fix first, these are foundational
2. **High severity gaps** in PROTECT subcategories — these prevent or limit incident impact
3. **Any "No" response** — a missing capability is always higher priority than a partial one
4. **Partial responses** — improve these after addressing missing capabilities

---

## SOC 2 Readiness Assessment

If your organization needs to demonstrate readiness for a SOC 2 examination, CSFLite includes a standalone set of deliverables that map your governance assessment results to AICPA Trust Services Criteria.

> **Scope:** Security (CC1–CC9), Availability (A1), Confidentiality (C1). These deliverables are a readiness assessment only — they do not constitute SOC 2 compliance or an audit opinion.

### Step 1: Complete the Governance Assessment First

The SOC 2 deliverables are designed to be used after you have completed the standard governance assessment (see above). Your governance assessment results determine which SOC 2 criteria have coverage and which are gaps.

### Step 2: Review the Crosswalk

Open [`docs/soc2/csflite-soc2-crosswalk.md`](soc2/csflite-soc2-crosswalk.md) to see how your assessed controls map to each Trust Services Criterion. Each entry shows:

- The SOC 2 criterion and its mapped NIST CSF 2.0 subcategory
- Whether the subcategory is in the CSFLite 25 (`Yes` / `No`)
- A coverage rating: `full`, `partial`, or `gap`
- Notes on what is missing and which supplement questionnaire section addresses the gap

### Step 3: Complete the Supplement Questionnaire

For SOC 2 criteria that map to subcategories outside the CSFLite 25, complete the supplement questionnaire:

```bash
cp templates/soc2-supplement-questionnaire.csv templates/my_soc2_supplement.csv
```

Open the file and fill in the `response` column (Yes / Partial / No) along with any notes. The questionnaire covers five gap domains:

| Domain | SOC 2 Criteria |
|--------|----------------|
| Security awareness and communication | CC2 |
| Physical access controls | CC6.4 |
| Change management | CC8 |
| Business continuity planning | A1 |
| Data disposal | C1.2 |

### Step 4: Populate the Gap Analysis Template

Open [`docs/soc2/soc2-gap-analysis-template.md`](soc2/soc2-gap-analysis-template.md) and fill in the **Current State** and **Evidence Assessed** columns for each SOC 2 criterion using your exported `governance_assessment.csv` and supplement questionnaire responses. Coverage status and remediation recommendations are pre-populated from the crosswalk.

### Step 5: Complete the Executive Summary

Open [`docs/soc2/soc2-executive-summary-template.md`](soc2/soc2-executive-summary-template.md) and fill in the overall coverage score, criteria breakdown counts, and the top 3 priority remediation items identified in the gap analysis. This is the primary organization-facing deliverable.

---

## HIPAA Readiness Assessment

If your organization handles electronic Protected Health Information (ePHI) for US healthcare Covered Entities as a Business Associate, CSFLite includes a standalone set of deliverables that map your governance assessment results to the HIPAA Security Rule and Breach Notification Rule.

> **Scope:** Administrative Safeguards (§164.308), Physical Safeguards (§164.310), Technical Safeguards (§164.312), and Breach Notification Rule — BA obligations (§164.400–414). These deliverables are a readiness assessment only — they do not constitute HIPAA compliance, a HIPAA audit, or any certification.

### Step 1: Complete the Governance Assessment First

The HIPAA deliverables are designed to be used after you have completed the standard governance assessment (see above). Your governance assessment results determine which HIPAA standards have coverage and which are gaps.

### Step 2: Review the Crosswalk

Open [`docs/hipaa/csflite-hipaa-crosswalk.md`](hipaa/csflite-hipaa-crosswalk.md) to see how your assessed controls map to each HIPAA Security Rule standard and implementation specification. Each entry shows:

- The HIPAA section reference and implementation specification name
- Whether the specification is Required (R) or Addressable (A)
- The mapped NIST CSF 2.0 subcategory and whether it is in the CSFLite 25
- A coverage rating: `full`, `partial`, `gap`, or `advisory`
- Notes on ePHI scoping requirements and which supplement questions address gaps

### Step 3: Complete the Supplement Questionnaire

For HIPAA standards that map to subcategories outside the CSFLite 25, complete the supplement questionnaire:

```bash
cp templates/hipaa-supplement-questionnaire.csv templates/my_hipaa_supplement.csv
```

Open the file and fill in the `response` column (Yes / Partial / No) along with any notes. The questionnaire covers nine gap domains in this order:

| Q# | Topic | HIPAA Section |
|----|-------|---------------|
| Q1 | PHI data flow mapping (prerequisite) | §164.308(a)(1)(i) |
| Q2 | Physical safeguards — facility/workstation (remote/hybrid qualifier) | §164.310(a)(1), (b), (c) |
| Q3 | Device and media disposal | §164.310(d)(1)(i–ii) |
| Q4 | Security awareness and training | §164.308(a)(5) |
| Q5 | BAA existence verification | §164.308(b)(1), §164.314(a)(2)(i) |
| Q6 | Breach notification procedures | §164.410, §164.412 |
| Q7 | Contingency planning / BCP/DR | §164.308(a)(7) |
| Q8 | Workforce security | §164.308(a)(3) |
| Q9 | Minimum necessary standard | §164.308(a)(4) |

### Step 4: Populate the Gap Analysis Template

Open [`docs/hipaa/hipaa-gap-analysis-template.md`](hipaa/hipaa-gap-analysis-template.md) and fill in the **Current State** and **Evidence Assessed** columns for each HIPAA standard using your exported `governance_assessment.csv` and supplement questionnaire responses. Coverage status and remediation recommendations are pre-populated from the crosswalk.

### Step 5: Complete the Executive Summary

Open [`docs/hipaa/hipaa-executive-summary-template.md`](hipaa/hipaa-executive-summary-template.md) and fill in the overall coverage score, HIPAA standards breakdown counts, and the top 3 priority remediation items. This is the primary organization-facing deliverable and is limited to one page.

---

## Troubleshooting

| Problem | What to do |
|---------|------------|
| The container does not start | Run `docker compose logs`. The error names the setting to fix |
| `CSFLITE_SECRET_KEY is not set` | Set it in `.env` |
| Migrate cannot open the database | On Linux, run `sudo chown 10001:10001 var` |
| A "Something went wrong" page | Run `docker compose logs` |
| Port 8000 is in use | Set `PORT` in `.env` |

---

## Change the Reference Data

The subcategories and their weights are in `data/csf_lookup.csv`. The application reads the file when it starts. The file is part of the image, so rebuild after an edit:

```bash
docker compose build
docker compose up -d
```

Old results do not change. New assessments use the new weights.

To use a file outside the image, put it in `./var` and set `CSFLITE_CSF_LOOKUP=/data/your-file.csv`.

---

## Explore Further

- [`docs/reference/top_25_sub_categories.md`](reference/top_25_sub_categories.md) — Subcategory definitions and selection rationale
- [`docs/reference/manual_remediation.md`](reference/manual_remediation.md) — Step-by-step remediation for all 25 subcategories

For questions or issues, open an issue on GitHub.

---

*Last updated: 2027-01-02*
