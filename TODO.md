# Implementation checklist

Updated: 2 December 2026. Target package-ready date: 10 December; deadline: 11 December 2026.

Status: steps 1-9 implementation/integration complete. The local Streamlit interface and CLI share Ollama `qwen3:8b`, deterministic policy checks, bounded correction/retry, and explicit degraded handling. All 340 offline tests pass, including 32 UI tests. Two actual browser case-3 assessments completed with validated JSON exports. See `docs/streamlit.md` and `reports/integration/ui_verification.json`. The separate step-8 three-completed/two-degraded smoke and remaining model-quality limits remain recorded for step 10. Paid OpenAI calls remain deferred.

## Local provider implementation

- [x] Confirm Ollama with `qwen3:8b` as the selected no-payment model path.
- [x] Install Ollama and download the selected model; enable local-only operation.
- [x] Add validated local configuration and a structured Ollama adapter.
- [x] Select the provider in the shared service and record actual provider/settings.
- [x] Test local requests, schema/error handling, configuration, and provider isolation offline: 235 tests pass.
- [x] Run and inspect all five supplied cases locally; save actual outputs, model identity, timing, usage, core checks, and explicit semantic-quality findings.
- [x] Compare thinking mode; retain non-thinking default because thinking increased latency and exhausted case 2's output budget.
- [x] Update setup instructions, verification status, and the overall checklist.

- [x] Planning: review the assignment and finalize policy, document, routing, fixture, confidence, and configurable history-threshold decisions.
- [x] **1. Project setup:** Python environment, installable package, dependencies/lock, validated configuration, setup diagnostics, secret exclusions, and verification checks. Local setup verified; actual model execution is tracked separately below.
- [x] **2. Policy registry:** preserve source rules separately from agreed prototype interpretations and configuration; validate integrity and package the registry for offline use.
- [x] **3. Data contracts:** validated claim input and seven-field output, confidence labels/scores, remarks, audit metadata, reference checks, JSON Schema exports, and offline validation commands.
- [x] **4. Synthetic fixtures:** complete the five scenarios, preserve intended gaps, record provenance, and define separate human-authored expectations with input/policy integrity checks.
- [x] **5. Policy checks:** documents, report equivalence, theft-photo exception, dates, coverage, risk, configurable history trigger, routing precedence, and grounded observation interface; verified against all five prepared scenarios and boundary cases.
- [x] **6. LLM integration:** local Ollama adapter plus optional OpenAI adapter, structured interpretation/explanation, evidence/reference validation, confidence, and audit assembly. All five actual local smokes match routing/core fields; 235 offline tests pass. This verifies integration, not uniformly correct prose; documented semantic findings remain for steps 8/10.
- [x] **7. End-to-end CLI:** local-only `triage --case`, exact readable headings or JSON stdout, result/audit exports, runtime inventory, safe exits, and configurable threshold. Verified with 31 new offline tests and a genuine case-2 CLI run.
- [x] **8. Reliability:** targeted unsupported-prose checks, application-owned citations, shared bounded retry/correction, context guard, explicit Low-confidence degraded states, injection defenses, and audit records. Archived case-1 police prose is rejected; original failures remain unchanged. Latest local smoke: three completed/two degraded, with model-quality limits retained for step 10.
- [x] **9. Streamlit interface:** input-only case selection, editable form/document table/history, safe validation/provenance, stale-result clearing, completed/degraded/error display, seven fields, policy/evidence references, human review boundary, and matching result/input JSON downloads. Verified offline and in the browser with actual local inference.
- [ ] **10. Evaluation:** repeat the five scenarios, standard path, boundaries, overrides, and failures; fix material issues and improve citation relevance. Initial local smoke review exists, with correct routes but nonuniform explanation quality.
- [ ] **11. Results report:** actual inputs/outputs, assessments, limitations, latency, usage, and available cost measurements.
- [ ] **12. Submission documentation:** verified run instructions, model/configuration details, assumptions, limitations, and improvements.
- [ ] **13. Solution design:** eight-page document, diagrams, real evaluation findings, PDF export, and visual inspection.
- [ ] **14. Verify and package:** clean installation, requirement review, archive/secret inspection, and submission-ready files.

## Step 9 details

- [x] Add a local Streamlit entry point, input-only case selection, and editable claim/document/history fields.
- [x] Validate inputs with safe field diagnostics, preserve unknowns/provenance, and clear stale results after edits.
- [x] Call the shared Ollama service on explicit submission, with progress, safe hard errors, and visible degraded status.
- [x] Display the seven assessment fields, confidence detail, theft remarks, policy/evidence references, and human decision boundary.
- [x] Provide matching result/input JSON downloads and collapsed run details without exposing credentials or running inference on rerenders.
- [x] Verify UI behavior offline, inspect the running browser UI and one actual local assessment, and update documentation/package evidence.

Step 9 verification (2 December 2026): 340 tests pass (32 new UI tests) using real Streamlit AppTest reruns and shared service/provider code with synthetic local HTTP. Tests cover all five scenarios, unknown versus empty inventory, table additions/edits and stable observation IDs, retained/edited provenance, scoped history parsing/size bounds, invalid inputs, threshold overrides, stale-result clearing, session isolation, safe completed/degraded/hard-error behavior, local-only provider enforcement, exact download snapshots, and no generation during validation/reference/download reruns. Browser-discovered raw-string JSON rendering and development-reload provenance issues have regression coverage. Model/policy/core-service behavior is unchanged.

Two genuine case-3 browser workflows completed using local `qwen3:8b`; the final result used two generation requests and took 7.764 seconds for the model pipeline with a warm model. It returned Likely covered, Manual review, the police report as the only gap, Medium/2 confidence, and the waived-photo remark. Actual result/input downloads were validated, compared to the loaded fixture, and retained with a screenshot. Browser inspection verified the corrected evidence viewer and readable panels that wrap on smaller windows. This is a UI smoke, not repeated model evaluation or officer signoff. See `reports/integration/ui_verification.json`; prior model-quality concerns remain open for step 10.

The UI uses the verified Streamlit 1.67+ API and an explicit pandas dependency for typed empty document tables. The refreshed lock retains existing runtime versions and also pins build tools. Source/wheel and isolated-wheel checks include UI modules, canonical input-only case resources, the source launcher/local config, documentation/tests/evidence, and credential exclusions. Local `.env` and the selected model/provider remain unchanged.

## Step 7 details

- [x] Add local-only `triage --case` using the shared service, with readable or JSON stdout.
- [x] Bound/validate inputs and settings, inspect the installed local model, and provide safe actionable failures.
- [x] Export the contract-compliant result and optional input/run/runtime audit without overwriting files or publishing failed runs.
- [x] Verify CLI success/error paths through mocked local HTTP: 31 new tests, 266 total; separate from actual model evidence.
- [x] Complete a real `qwen3:8b` CLI run on case 2; inspect and retain matching result/audit exports and measured verification evidence.
- [x] Update documentation and verify lint, formatting, dependencies, source/wheel contents, configured-secret exclusion, and isolated-wheel CLI execution outside the project.

Step 7 verification (2 December 2026): 266 tests pass, including 31 new CLI tests through the real service and synthetic local HTTP. Tests cover all five scenarios, exact headings/theft remarks, result/audit round trips and identity, threshold overrides, bad inputs/configuration, remote-provider rejection, stopped/missing/invalid runtime, failed/incomplete generation, interruptions, export conflicts, concurrent creation/rollback, and secret redaction. Lint/format/dependency/build checks pass. The wheel runs CLI help, rejects bad input, and validates the actual audit from outside the workspace without importing evaluation answers or making requests. Distributions include the CLI modules/docs/tests and reviewed evidence, excluding local credentials/runtime files.

The genuine CLI case-2 assessment used two local generation requests and took 38.210 seconds for the model workflow, including its cold start. It returned Rejection review, no missing documents, and High/3 confidence with correct exclusion reasoning. Result/audit exports match and their input hash/policy references validate. Reviewed copies and timing/usage/model identity are in `reports/integration/cli_verification.json`, `cli_case2.result.json`, and `cli_case2.run.json`. This is one actual CLI case, not a repeated CLI benchmark or claim-officer approval. The initially stopped server produced an actionable failure with no result; it was started locally with cloud disabled for verification.

## Step 8 details

- [x] Isolate the explanation writer from irrelevant raw inventory/history; attach application-owned citations covering the checked findings.
- [x] Check route, confidence, policy references, unsupported document/history/conflict prose, and final-decision language; regress saved failures.
- [x] Share one retry/correction allowance per phase, cap all generation attempts at four, and preserve the total deadline and honest usage traces, including unsent context-guard attempts.
- [x] Return explicit Low-confidence deterministic degraded results on recoverable model failures; retain reliable specialist routes and prevent unreviewed Standard processing.
- [x] Expose degraded results consistently in CLI/export/audit with exit 5; preserve hard errors for invalid setup/policy, authentication/permission failures, and interrupts.
- [x] Verify offline failures/corrections/context/injection cases and actual local outputs; update docs and package evidence.

Step 8 verification (2 December 2026): 308 offline tests pass (42 more than step 7), with lint/format/dependency checks passing. Tests cover shared retry/correction slots, the four-attempt cap, deadlines, refusals, invalid/hidden/structured-field evidence, named unmentioned versus unresolved slots, unsupported prose/confidence/alternative routes, injection attempts, hard authentication failures, unsent context guards, unknown usage, explicit degraded CLI exports, and retained specialist routes. Current prose checks also allow explicit statements that conflicts are absent.

Source/wheel builds, packaged module/prompt/docs/test/evidence inclusion, configured-secret/local-environment exclusion, report/source hashes, and isolated-wheel execution outside the workspace pass. The installed wheel loads current prompts, validates all five new audits, renders CLI help, and constructs a zero-request fallback without importing evaluation targets or making requests.

The latest local verification uses actual `qwen3:8b` calls, not simulated responses. Cases 3/4/5 completed; cases 1/2 exhausted correction and returned explicit degraded Low/1 results. All five retain the expected routes, allowed coverage, exact missing/risk codes, and remarks. Case 4's single correction fixed a wrong history count. Case 1's writer repeatedly penalized clear document gaps with Low confidence; case 2 failed route wording and then the conflict-prose check. Neither discarded explanation is presented as completed. A controlled unavailable loopback endpoint returns a contract-valid zero-generation Manual-review fallback with unknown usage and exit 5, without changing `.env`.

Known police-report prose and inventory/history citation issues are addressed by regression checks, filtered writer context, and application-owned references to full checked sources. Detailed comparison also caught an omitted severe-damage flag during development; revised extraction guidance restored it in the latest case 4. Remaining interpretation weaknesses include negative observations not entailed by their quoted narratives; they do not affect these fixtures' routes but need evaluation and improvement. Targeted checks do not prove general entailment or injection immunity. The report preserves development failures, an earlier actual successful correction, measured latency/usage, model identity, file hashes, and assistant review, separately from the latest outcomes. Repeated accuracy evaluation and claim-officer review remain open.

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

The rules-only evidence remains explicitly labeled `manual_test` and `ai_generated: false`. Step 6 adds separate actual Ollama interpretation/summary/explanation/confidence outputs, with their own verification evidence and semantic-quality findings.

## Step 6 details

- [x] Verify current official Responses/Structured Outputs guidance and the installed OpenAI SDK interface.
- [x] Implement an actual asynchronous OpenAI Responses adapter, strict wire schemas, local parsing, refusal/incomplete/error checks, and no tools or automatic input truncation.
- [x] Package versioned interpretation and explanation/confidence prompts with full trusted policy/effective configuration; keep untrusted input data separate and omit identifiers/provenance from model context.
- [x] Implement the two-stage service: grounded draft -> validated `ClaimFacts` -> deterministic policy checks -> generated explanation/confidence -> validated seven-field output with application-owned audit metadata.
- [x] Keep computed coverage, route, missing information, risk flags, and remarks outside model control; validate citations, exact quotes, actual routing references, confidence mapping, and unsupported High confidence.
- [x] Add bounded asynchronous timeouts/deadline, at most one transient retry per phase, a four-request cap, safe typed errors, and usage that stays unknown when reporting is incomplete.
- [x] Add prompt/input fingerprints, request limits, actual call/model/usage traces, and uniquely saved successful smoke outputs; never manufacture a completed result on failure.
- [x] Verify 34 offline SDK/HTTP tests plus the prior suite: 209 total pass. Tests include both stages/all five scenarios, invalid grounding/overrides, confidence, privacy boundaries, transient errors, quota exhaustion, refusals, and deadlines.
- [x] Configure the local ignored `.env` and verify selected-model metadata access without exposing the API key.
- [x] Diagnose live failure as HTTP 429 `credit_balance_exhausted` / `insufficient_quota`; fix classification so quota exhaustion is not retried.
- [x] Verify lint, formatting, dependency consistency, source/wheel builds, packaged runtime prompts, isolated-wheel service loading, and exclusion of the configured secret/local environment from distributions.
- [x] Record the user's no-payment constraint; defer paid OpenAI verification without blocking independent CLI, reliability, UI, and documentation work.
- [x] Check local inference feasibility, select Ollama/`qwen3:8b`, install runtime/model, and implement adapter/configuration changes; keep real inference separate from mocked HTTP tests.
- [x] Complete and review actual workflows through the selected local model: five non-thinking cases plus one thinking comparison; keep semantic-quality findings separate from successful structural integration.

Step 6 evidence is `reports/integration/verification.json` and `reports/integration/local_smoke_review.json`, linked to unique actual outputs under `reports/runs/`. The original OpenAI failure is retained separately in `reports/integration/openai_verification_2026-12-01.json`. These are historical step-6 findings, not claims that earlier prose has been retroactively fixed. Step 7 adds the CLI; step 8 adds reliability/fallback and separate evidence above. Repeated evaluation remains open.

### Local verification evidence

All five non-thinking supplied cases completed in 18.674-30.853 seconds each, using exactly two model calls per case. Routing, allowed coverage, exact missing-information/risk codes, and policy-owned output fields match the prepared targets. The review is by the assistant, not claim-officer signoff or a production benchmark. Case 1 has an incorrect police-report implication in prose; cases 3/4 have weaker generated citation relevance. Preserve these findings rather than claiming all explanations pass. Case 2 is a clear successful exclusion example, and case 5 retains uncertainty about the late reason. A thinking case-1 comparison took 84.938 seconds; thinking case 2 hit the output cap and failed closed.

Local implementation adds named nullable observation/reference slots, exact input-derived evidence choices, separate policy-ID namespaces, and a constrained actual routing rule. It converts to the unchanged shared contracts and retains all common validation. Dynamic response-schema hashes are recorded in newer call traces; earlier saved runs predate that additional audit field and were not backfilled. Lint/format, dependency consistency, archive/secret inspection, and isolated-wheel loading are verified separately; installed lock resolution currently has 59 pins.

## Budget decision and actual-model verification

The user selected Ollama/`qwen3:8b` and does not want to make a payment. Do not purchase credit or make paid API calls. The local runtime and model are installed, and the local provider is implemented. The assignment requires a runnable AI prototype and results for at least three supplied cases; actual outputs and semantic findings remain separate from mocked HTTP tests. The historical OpenAI billing failure is not a requirement to fund that account. Do not put API keys in this checklist, reports, or chat.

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

### Step 6 verification status

235 tests pass: the previous 209 plus 26 local-provider/configuration/transport tests. Lint, formatting, dependencies, and source/wheel builds pass. Installed versions match all 59 current lock pins. Packaging excludes credentials and local runtime/model files; isolated Python loads the packaged local provider, policy, prompts, and wire contracts without importing evaluation answers or making requests. Five actual local smokes plus a thinking comparison are saved separately from mocked tests. Earlier OpenAI attempts failed for exhausted credit, with unknown usage retained as unknown; their historical report remains separate. Local routing/core fields match all five targets, while the review retains prose/citation weaknesses. No paid API calls were needed for local verification.
