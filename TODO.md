# Implementation checklist

Updated: 1 December 2026. Target package-ready date: 10 December; deadline: 11 December 2026.

Status: steps 1-5 complete; step 6 (LLM integration) is next. Checkboxes indicate completed milestones, not scheduled work. This checklist is updated as each milestone finishes.

- [x] Planning: review the assignment and finalize policy, document, routing, fixture, confidence, and configurable history-threshold decisions.
- [x] **1. Project setup:** Python environment, installable package, dependencies/lock, validated configuration, setup diagnostics, secret exclusions, and verification checks. Local setup verified; live API access remains the external prerequisite below.
- [x] **2. Policy registry:** preserve source rules separately from agreed prototype interpretations and configuration; validate integrity and package the registry for offline use.
- [x] **3. Data contracts:** validated claim input and seven-field output, confidence labels/scores, remarks, audit metadata, reference checks, JSON Schema exports, and offline validation commands.
- [x] **4. Synthetic fixtures:** complete the five scenarios, preserve intended gaps, record provenance, and define separate human-authored expectations with input/policy integrity checks.
- [x] **5. Policy checks:** documents, report equivalence, theft-photo exception, dates, coverage, risk, configurable history trigger, routing precedence, and grounded observation interface; verified against all five prepared scenarios and boundary cases.
- [ ] **6. LLM integration:** actual provider adapter, structured interpretation/explanation, full policy grounding, and confidence rationale.
- [ ] **7. End-to-end CLI:** genuine model-assisted single-case result and export.
- [ ] **8. Reliability:** consistency checks, bounded retries, failure/degraded states, injection defenses, and versioned audit records.
- [ ] **9. Streamlit interface:** case selection, editable input, results, policy references, review boundary, and JSON export.
- [ ] **10. Evaluation:** five scenarios, repeated runs, standard path, boundaries, configuration overrides, and failures; fix material issues.
- [ ] **11. Results report:** actual inputs/outputs, assessments, limitations, latency, usage, and available cost measurements.
- [ ] **12. Submission documentation:** verified run instructions, model/configuration details, assumptions, limitations, and improvements.
- [ ] **13. Solution design:** eight-page document, diagrams, real evaluation findings, PDF export, and visual inspection.
- [ ] **14. Verify and package:** clean installation, requirement review, archive/secret inspection, and submission-ready files.

## Step 1 details

- [x] Inspect the workspace and finalized plan; preserve existing files.
- [x] Identify a compatible local interpreter: Python 3.13.9.
- [x] Install project and development dependencies in `.venv`.
- [x] Save pinned dependency resolution in `requirements.lock`; verify all 62 pinned entries match installed versions.
- [x] Validate configuration and setup CLI; run offline tests, lint, and packaging checks.
- [x] Check credential/model availability without exposing values: neither `OPENAI_API_KEY` nor `MODEL_NAME` is configured in the current environment; no local `.env` exists.

## Step 2 details

- [x] Encode all 21 source rules with stable IDs, source fragments, applicable document scopes, PDF pages, and source-file fingerprint.
- [x] Encode all 12 agreed interpretations separately with explicit authority and references to source rule IDs.
- [x] Store typed operational defaults: report equivalence, theft-photo remark/exception, evidence subjects, late filing, history window, route precedence, confidence scores, and human decision boundary.
- [x] Add immutable validated records, fail-closed registry loading, and separate registry/effective-configuration fingerprints.
- [x] Apply the configurable history-threshold override to an effective record and grounding context without mutating the source/default data.
- [x] Provide a human-readable reference in `policy/policy_rules.md` and offline `claim-triage check-policy` diagnostics.
- [x] Verify installed-wheel loading outside the project directory and inclusion of the policy resource in distributions.
- [x] Run the complete current suite: 30 tests pass; lint, format, and package builds pass.

Step 2 encodes and validates policy data. Registry loading alone does not evaluate a claim; those behaviors are now implemented separately by the step 5 engine.

## Step 3 details

- [x] Define versioned `ClaimInput`, document observations/subjects, scoped aggregate/raw history, and field-level provenance; distinguish null from empty/zero.
- [x] Preserve original narrative/labels, normalize a small explicit document-alias set, reject invalid dates/counts/IDs, and retain material discrepancies for later rule checks.
- [x] Define all seven mandatory assessment fields, exact enums/headings, High/3-Medium/2-Low/1 mapping, confidence rationale, and nonblocking remarks.
- [x] Separate application-owned run metadata from model assessment; validate completed/degraded/replay modes, aware timestamps, usage, effective policy fingerprints, and the human-review boundary.
- [x] Add claim identity, expected run configuration, rule/reference, JSON Pointer, and exact evidence-quote/span checks; document semantic validation boundaries.
- [x] Publish input/assessment/output JSON Schema exports and the human-readable `docs/data_contracts.md` reference.
- [x] Add offline `show-schema` and `validate-claim` CLI commands with bounded file input and value-redacted validation diagnostics.
- [x] Verify all 95 tests, lint/format checks, dependency consistency, schema validity/parity, distribution contents, and isolated-wheel contract loading.

These contracts do not calculate eligibility, document applicability, dates/history windows, or routing; the separate step 5 engine does. The scenario fixtures are separate artifacts prepared in step 4; synthetic test/reference objects are not live AI results.

## Step 4 details

- [x] Prepare five standalone `ClaimInput` files in `data/cases/` with complete synthetic background and each intentional scenario condition preserved.
- [x] Retain original assignment input summaries separately in `data/source_cases.json`, tied to the source PDF fingerprint/page.
- [x] Label every leaf field's origin; preserve source document labels and distinguish synthetic observation IDs from uploaded files.
- [x] Keep case 1's two third-party gaps, case 2's complete reports via police-report equivalence, and case 3's police-only gap plus nonblocking theft-photo remark.
- [x] Preserve case 4's single unclear photo, severe damage, and four dated prior claims; preserve case 5's exact 45-day delay and unknown late reason/validity.
- [x] Define all seven fields of human-authored reference assessments, exact information/risk finding codes, allowed coverage alternatives, reasoning criteria, prohibited conclusions, and advisory confidence.
- [x] Record case 5's agreed Manual review default separately from the brief's broader Manual/Rejection-review allowance.
- [x] Add typed expectation loading and input/policy hash checks; runtime input loading needs no expected answers.
- [x] Add offline `check-scenarios` diagnostics, scenario documentation, source-distribution artifacts, and integrity tests.
- [x] Verify the complete 115-test suite, lint/format/build checks, source archive contents, and isolated-wheel input loading without importing evaluation answers.

Step 4 established inputs and targets only. Step 5 now adds the separate rules-only comparisons below; no actual model outputs or AI benchmark are claimed.

## Step 5 details

- [x] Implement immutable `PolicyCheckResult` and findings with rule/interpretation IDs, input evidence, applied configuration, timing/history values, and explicit non-AI/human-review flags.
- [x] Add `ClaimFacts` with cited tri-state observations; reject invalid references, duplicate indicators, wrong claim IDs, and fabricated quotes/spans. Do not classify narratives with keywords or read evaluation answers.
- [x] Check every applicable document, report equivalence, theft-photo remark, vehicle evidence subject, shared evidence, unknown submission, and inadequate evidence; deduplicate report requests.
- [x] Implement calendar-day filing checks, exact 30-day boundary, reported/date discrepancies, unknown versus explicitly invalid reasons, and officer-validity follow-up.
- [x] Implement submission-anchored calendar-month history, current-claim exclusion, inclusive boundary/leap-day handling, scoped aggregates, dated records, partial lower bounds, and contradiction handling without annualization or invented zeros.
- [x] Apply configurable repeated-claims thresholds and independent severe-damage/weak-evidence, suspicious-pattern, and material-inconsistency triggers; keep ordinary conflicts distinct.
- [x] Apply all exclusion branches, coverage/routing separation, accepted route precedence, and retention of secondary flags. Unreviewed narratives cannot qualify for Standard processing.
- [x] Add offline `check-rules`, manual test observations, and reproducible `evaluation/check_rules.py`; save actual deterministic results in `reports/rules/results.json`.
- [x] Match all five prepared cases on route, permitted coverage, exact missing-information/risk codes, and remarks using manual observations.
- [x] Verify the 175-test suite, lint/format/dependency/build checks, code/report fingerprint agreement, archive contents, and isolated-wheel policy execution without evaluation answers.

LLM interpretation, AI confidence/summary/explanation, provider calls, and genuine model-assisted triage remain in steps 6-7. The rules-only evidence is explicitly labeled `manual_test` and `ai_generated: false`.

## External prerequisite for live integration

Configure `OPENAI_API_KEY` and `MODEL_NAME` locally in `.env` before live provider checks. Actual account/model access is **unverified**. This does not prevent policy, schema, fixture, and offline test development. Do not put API keys in this checklist, reports, or chat.

## Verification log

Completed on 1 December 2026 using Python 3.13.9 on macOS Apple Silicon:

| Check | Result |
|---|---|
| `python -m pytest -q` | 12 passed; offline configuration, precedence, timeout, threshold, and secret-redaction tests |
| `ruff check .` | Passed |
| `ruff format --check .` | Passed |
| `python -m pip check` | No broken requirements |
| Installed versions versus `requirements.lock` | All 62 pinned entries match |
| `python -m build --no-isolation` | Source archive and wheel built successfully |
| Archive/ignore inspection | Source includes lock and `.env.example`; archives exclude `.env`/`.venv`; local secret/environment ignore rules verified |
| `claim-triage check-setup` | Valid local setup; default threshold 3, window 12 months, current claim excluded |
| Live model access | Unverified: key/model not configured; zero API requests |

The step 1 checks above were setup/packaging checks, not the later clean-environment reproduction milestone. Step 5 now adds actual deterministic policy checks; no model-assisted claim assessment has been performed.

### Step 2 verification

Completed 1 December 2026: 30 total tests passed (12 setup tests plus 18 policy tests), lint/format checks passed, and source/wheel builds succeeded. Checks cover incomplete/corrupt registries, source/interpretation separation, reference integrity, threshold overrides, stable fingerprints, Markdown parity, and offline diagnostics without credential disclosure. The wheel's registry loads from `/tmp` using isolated Python, and its source-file fingerprint matches the supplied PDF. No API requests were made.

### Step 3 verification

Completed 1 December 2026: 95 total tests passed (65 new contract/CLI tests), with lint, formatting, dependency checks, and source/wheel builds passing. All three exported schemas are valid Draft 2020-12 documents and match their Python models. The source archive includes contract documentation/schema files and excludes `.env`/`.venv`; isolated Python loads the contracts directly from the wheel outside the workspace. No provider request or claim triage was performed.

### Step 4 verification

Completed 1 December 2026: 115 total tests passed (20 new scenario tests). All five inputs satisfy `ClaimInput`; every leaf has unique, resolvable provenance. Expectations match input hashes and the default policy snapshot. Tests check exact intended gaps, fixed dates/history, reference separation, stale/corrupt artifacts, and safe offline CLI behavior. Lint/format and source/wheel builds pass; the source archive includes scenario artifacts and excludes local secrets/environment. Isolated-wheel loading confirms runtime inputs do not import evaluation answers. Zero API requests and no policy/model assessment were performed.

### Step 5 verification

Completed 1 December 2026: 175 total tests passed (60 new policy/fact/CLI/report tests). All five deterministic scenario checks match routing, allowed coverage, exact finding codes, and remarks using explicitly manual observations. Cases include the standard path, every exclusion, history/timing boundaries and overrides, current-claim exclusion, leap days, unknown/conflicting data, optional theft photos, report equivalence, shared/unclear evidence, and referral precedence. Lint/format/dependency checks and source/wheel builds pass. Report fingerprints match current code and wheel; isolated execution works outside the workspace without importing evaluation targets. The source archive includes manual observations and deterministic evidence but excludes local secrets/environment. Zero provider requests; AI interpretation/explanation remains untested until integration.
