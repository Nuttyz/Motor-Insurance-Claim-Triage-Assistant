# Motor Insurance Claim Triage Assistant

Revised 3 December 2026 | Section 3.1 structure | Metadata-based prototype

## 1. Business problem and pain points

Claim officers manually read incident descriptions, compare policy rules, check documents and examine claim history. The assignment identifies long handling time, inconsistent initial review, delayed risk detection and repeated requests for missing information. No insurer workflow study or operating baseline was collected for this prototype.

| Operational pain point | Expected value and future pilot measure |
|---|---|
| Repeated reading and policy checks | Reduce officer triage effort; compare median officer handling time with a manual baseline. |
| Inconsistent requirements and referrals | Improve checklist completeness and specialist routing agreement; measure missed items and officer corrections. |
| Late discovery of weak evidence or exclusions | Surface evidence-backed risk signals earlier; measure appropriate referrals and false positives. |
| Back-and-forth over missing information | Produce specific follow-up requests; measure clarification rounds and time to a complete claim. |

**Business value is proposed, not measured.** Local inference latency is a system measurement, not evidence of officer time saved or financial return. Final approval, rejection, settlement, payment and customer communication remain human responsibilities.

## 2. Target users and user journey

The primary user is a claim officer. Supervisors inspect quality and overrides; specialist reviewers investigate supported fraud/exclusion referrals. Customer claim submission occurs upstream; a customer portal and live insurer integration are outside this MVP.

:::diagram workflow

For a normal claim, the officer enters or receives a claim record and declared document inventory, checks available information, runs triage, and reviews the seven outputs with sources. The officer obtains clarification or refers/proceeds under the insurer's process. Additional evidence starts another assessment; UI edits clear stale results. JSON downloads preserve the assessed input and result.

**Demonstration is a separate purpose:** Case 1-5 selection prefills synthetic inputs into the same pipeline. It does not choose a claim category or load an expected answer. The current UI combines New claim and examples under Starting point; clearer demo separation is a proposed usability improvement, not implemented functionality.

Source: assignment pages 3-5 and 7; R1-R3. Only synthetic data is used. Agreed deadline: 11 December 2026.

<!-- PAGE -->

## 3. AI use case definition

**Use case:** produce a traceable preliminary assessment from claim information, declared document metadata, scoped history and policy. The officer reviews evidence and decides the next action. Any valid claim record is accepted; the five examples are evaluation fixtures.

### Scope and inputs

| Input | Prototype handling |
|---|---|
| Claim/customer identifier, vehicle and incident narrative | Form or ClaimInput JSON; only a claim ID is required structurally. Sparse claims retain unknowns and require follow-up. |
| Incident/submission dates, declared documents and claim history | Validate formats and consistency; preserve absent, unknown, missing and inadequate states separately. |
| Policy, territory status and late-reason assessment | Use the supplied registry and explicit facts. No geographic boundaries or reason-validity tests are invented. |

### Outputs and decision boundary

The seven required fields are **Claim Summary; Initial Coverage Assessment; Missing Information; Risk Flags; Recommended Routing; Reasoning; Confidence Level**. JSON adds confidence score/rationale, remarks and application-owned audit metadata.

| Output category | Allowed values / meaning |
|---|---|
| Initial coverage | Likely covered; Possibly covered; Not covered; Cannot determine. This is preliminary policy applicability. |
| Recommended routing | Standard processing; Manual review; Fraud review; Rejection review. A referral is not a final decision or proof of fraud. |
| Assessment confidence | High/3; Medium/2 (normal); Low/1, with rationale. Ordinal, uncalibrated and not a payment or fraud probability. |

**In scope:** narrative interpretation, policy/document/time/history checks, missing-item and risk identification, explanations, references and exports. **Out of scope:** document upload/OCR/vision/authenticity verification, final claim actions, settlement calculation, production fraud training and enterprise deployment. Unknown information triggers follow-up; a clear missing-document referral can still have high confidence.

### Success criteria and current evidence

| Criterion / prototype target | Observed final-batch result |
|---|---|
| Complete validated outputs and matching policy/checklist fields for every case | 41 returned contracts and 41/41 policy matches, including six explicit degraded outputs. |
| All applicable missing items, with no invented requests | 32 true-positive requests, zero false positives/negatives; scope is supplied metadata, not document contents. |
| Correct interpretation and grounded explanation | 33/41 exact extractions; 27/41 combined passes. Unsupported/omitted facts and prose defects remain; this target is not fully met. |
| Human authority and visible failures | Human-review metadata retained for all 41; no final-action integration. Degraded Low/1 is not completed AI success. |

Source: assignment sections 3.2, 4 and 6; R1-R3. Production readiness is unproven.

<!-- PAGE -->

## 4. Conceptual solution design

At business level, the assistant converts available claim information into an officer review pack: what happened, which policy rules may apply, what is missing, what warrants referral and why. The officer can challenge the interpretation, obtain evidence and reassess; uncertainty is retained rather than resolved by assumption.

The process receives and normalizes a claim while preserving unknowns; interprets the incident; checks policy applicability and all required information; and produces a review pack. Coverage and routing are separate assessments. The officer reviews the evidence and explanation, requests missing information or refers/proceeds under the insurer's process. Additional evidence triggers reassessment; no automated claim action is executed.

Routing precedence is **Rejection > Fraud > Manual > Standard**, preserving secondary flags. A clear exclusion takes priority; supported fraud indicators can independently trigger referral; other missing/uncertain/conflicting information requires Manual review.

## 5. Technical architecture design

:::diagram architecture

| Layer / actual modules | Responsibility and interface |
|---|---|
| Streamlit ui.py / triage_cli.py | Editable form or JSON; validation, shared-service call, status/references and optional exports. Both entry points select local inference. |
| service.py / rules.py / schemas.py | Orchestrate interpretation, Python policy checks and explanation; enforce schemas, evidence/prose checks, deadlines and fallback. |
| policy.py / prompting.py / ollama_provider.py | Load packaged policy/prompts and call native loopback /api/chat with JSON Schema; temperature 0, thinking off, proxies/redirects disabled. |

Data sources are the officer-entered record/JSON, supplied inventory/history and packaged registry. No retrieval layer, production database or insurer API is implemented. The startup script disables Ollama cloud features; inventory preflight verifies version/model identity, not server configuration.

Optional CLI audit exports retain input, accepted facts, policy/result, settings, hashes, timing, usage and attempt codes. UI state is session-local. Credentials/raw errors are omitted. Evaluation targets and rejected diagnostic drafts remain separate from runtime input/final outputs. Future integrations need access/retention controls, ownership and rollback.

Source: R2, R5. Solid connections are implemented calls; the dashed future boundary is unconnected.

<!-- PAGE -->

## 6. Model and technique selection

The prototype uses a **hybrid LLM + rules + fixed workflow**. Local Ollama qwen3:8b meets the no-paid-provider constraint and has verified inference. Selection reflects feasibility, not proven superiority; page 6 reports quality limits.

| Technique | Use and rationale |
|---|---|
| LLM extraction/classification | Classify narrative events/risk observations; generate summary, checked-result explanation and confidence. No trained fraud classifier is claimed. |
| Deterministic rules | Compute dates, document requirements, history, exclusions and route precedence. Correct results depend on correct inputs/observations. |
| Direct context injection | Supply all 21 source rules and 12 agreed interpretations. The policy is short; RAG/vector search would add retrieval failure modes without a demonstrated need. |
| Fixed orchestration | Two schema-constrained phases with bounded correction, not a tool-using autonomous agent. Two calls add latency but expose interpretation and explanation failures separately. |

Rules alone miss varied language; unconstrained LLM decisions weaken checklist/arithmetic control. Model changes need annotated data and new evaluation; version/date-filtered RAG is a future option for larger policy libraries.

## 7. Data requirements

| Data / source | Quality requirement and present boundary |
|---|---|
| Policy registry: packaged policy_rules.json | Preserve original wording/pages and separately version user interpretations. Record registry/effective-policy fingerprints; no external insurance terms are added. |
| Claim record: officer form or JSON | Identity, vehicle, narrative and known dates; validate types/order and retain conflicts. No dates or cause are silently filled. |
| History: supplied scoped count or dated records | Align to submission and 12 calendar months, exclude current claim and preserve unknown/partial history. No live insurer lookup or annualization of a 24-month count. |
| Geography / late reason: supplied facts and officer assessment | No territory is provided. Missing late reason is unknown, not invalid; known validity needs an assessment source. |

### Declared document metadata table - retained MVP input

| Field group | Meaning and validation |
|---|---|
| document_id / document_type | Stable identifier and canonical type, such as claim form, driving license, registration, photo, incident/police report or third-party evidence. |
| status / quality | submitted, missing or unknown; not_assessed, adequate or unclear. Unknown/unsubmitted evidence cannot be claimed assessed. |
| subject / description | Customer vehicle, third-party vehicle, both or unknown; optional descriptive text. Customer-only photos do not establish the other vehicle's damage evidence. |

The table is **declared information**: no attachment reading, OCR, photo inspection or authenticity verification. Quality is supplied metadata. Original summaries, provenance, synthetic background and golden answers stay distinct. Only fixtures receive labeled completion; runtime claims do not.

Source: R2, R3, R5. Model/runtime identity, context and reproducibility settings are on page 8.

<!-- PAGE -->

## 8. Prompting / RAG / workflow design

:::diagram pipeline

**Prompt structure:** trusted system instructions contain full policy, interpretations and focused task/schema requirements. Claim JSON is separate and untrusted; expected answers are excluded. Grounding is direct, with no retrieval stage.

**Interpretation v7** sees narrative/document descriptions, hiding structured defaults/history. Nullable event evidence and nine observation slots distinguish present, denied, unresolved and unmentioned facts. Exact quotes/pointers and conservative English denial cues are checked; this is not general entailment verification.

**Python checks** combine accepted observations with structured input. **Explanation v7** receives checked findings and scoped uncertainty, returning summary, justification body, confidence label and rationale. Python prefixes the computed route, maps its score and attaches references. Pydantic contracts enforce fields/enums and context invariants; valid JSON/quotes do not prove truth.

**Guardrails/fallback:** reject selected unsupported factual/policy/confidence/final-action statements. Retry/correction shares one second attempt per phase: four overall, 120s per call, 300s total. Corrections use safe codes. Conservative byte sizing can over-reject; no silent truncation occurs. Recoverable failure is degraded Low/1, preserving supported specialist routes and replacing unverified Standard with Manual. Invalid setup/inventory can fail hard.

### Actual output schema example - case 3, final repeat 1

Actual saved input: stolen vehicle, police report missing (DOC-06). INT-02 waives photos with a remark; INT-01 gives report equivalence. The table copies the seven actual output fields.

:::actual case3

Source: R1 case_3_repeat_1; R3, R5. R1 retains full input, rationale, waiver remark and metadata. No new inference.

<!-- PAGE -->

## 9. Evaluation method

The 2 December 2026 evaluation uses separately stored expectations to test the **entire hybrid pipeline**, plus rule/contract/provider-fault tests to isolate failures. The fixed development suite has 29 unique synthetic inputs: five supplied scenarios and one Standard path repeated three times (18 workflows), plus 23 one-off challenges, for 41 actual local workflows. All targets stay outside model payloads; prompts were tuned using these cases, so the suite is not held out.

:::metrics evaluation

:::results core

**Quality criteria:** policy agreement requires expected route, allowed coverage and exact missing/risk codes/remarks. Exact extraction compares event and all narrative observations. Combined pass additionally requires completed status. Missing-item micro precision/recall are 1.0/1.0 (32 true positives, zero false positives/negatives); the document/contact subset has 21 true positives. This measures checklist behavior on supplied metadata, not contents. All six core routes are stable; temperature-zero repeats are not independent samples.

**Review method:** inspect actual output against source input and fixed expectations; classify it correct, incomplete or risky; review sources, unsupported assertions, omitted facts, confidence and human authority. All 18 core final texts and first-repeat reasoning/confidence for 29 inputs were reviewed by the assistant. No independent claim officer signed off, and no exhaustive truth proof was performed. A future officer benchmark should record disagreements and corrections.

**Error analysis:** Case 1 omits third-party involvement but structured input preserves the gaps. Case 4 infers an unstated cause and refers to empty remarks; mocked structured collision supports coverage. Case 2 degrades in all repeats under conservative conflict checks, preserving the exclusion. Case 3 correctly requests only police report and waives photos. Case 5 requests a reason and keeps validity unknown; the agreed Manual default fits the brief's Manual/Rejection allowance. Standard prose incorrectly suggests verification is unnecessary.

Challenges cover filing/history boundaries, overrides, unknowns, conflicts, denial and injection: 23/23 policy, 21/23 extraction, 18/23 combined. Remaining omissions/accepted uncertainty errors are documented. Core combined passes rose 3/18 to 9/18 versus baseline, not a generalization claim. Separate evidence: 368 clean-install offline tests, 60/60 simulated faults with no HTTP/inference, and four zero-generation connector checks. Do not combine these denominators with real-model accuracy.

Source: R1, R4. Every supplied-case input, unchanged output, repeat and candidate assessment is retained.

<!-- PAGE -->

## 10. Risks and mitigation

| Risk | Implemented control | Residual limitation / next mitigation |
|---|---|---|
| Hallucination / evidence quality | Full policy, quoted evidence, Python decisions and targeted consistency checks. | Quotes/schema do not establish entailment. Omitted facts, invented causes and accepted-prose defects require broader independent review. |
| Privacy / security / injection | Synthetic data, private configuration, loopback services, separated trusted/untrusted context, no tools or final actions. | No production authentication, tenant isolation or hardened deployment. One injection case is not a security audit. Add access/retention controls and adversarial tests. |
| Explainability / audit | Original-vs-interpretation IDs, evidence pointers, policy/input/prompt/schema hashes, runtime identity and attempt metadata. | References establish provenance, not every sentence's correctness; optional audits contain claim data and are not signed attestations. |
| Availability / operations | Deadlines, bounded attempts, safe errors and visible degraded Low/1; no paid fallback. | Six workflows degraded. Context over-rejection, cold start and export interruption remain. No concurrency/SLA validation; add load tests, ownership and rollback. |
| Fraud / confidence misuse | Human authority, neutral referrals, configurable history heuristic and independent severe/weak-evidence signal. | No validated fraud cutoff, fairness study or calibrated probability. Standard is not approval; Fraud review does not prove fraud. |

### Actual latency, usage and cost

:::measurements performance

Pipeline timing includes corrections and excludes runtime inventory, export and UI interaction. p95 uses nearest rank; warmup/cache/device load were uncontrolled. Usage includes rejected responses and repeated context; native Ollama counts are not another provider's billing tokens. Missing failure usage stays null, not zero.

The batch uses 19 correction slots: 18 requests sent, one blocked by context sizing; 101 traces represent 100 generation attempts. **API fees are USD 0 for these local workflows.** Power/energy, hardware amortization, labor and total operating cost were not measured; no invoice/power meter was inspected and no business savings are claimed.

All 41 outputs retain human-review metadata. An officer must inspect facts, documents and explanations, confirm reason validity where needed and own every final decision. Production monitoring should track groundedness/omission errors, officer overrides, missing-item/referral agreement, degraded rate, latency and resource cost, with an approved incident/rollback process; this is proposed future work.

Source: R1, R4, R6. Historical integration, simulated usage and the separate clean-install smoke are excluded from these 41-workflow measurements.

<!-- PAGE -->

## 11. MVP scope and roadmap

**Implemented MVP:** local CLI/UI, general claim entry, declared metadata table, scoped history, versioned policy/contracts, narrative interpretation, deterministic checks, explanations/confidence, references, explicit degradation and JSON exports. Optional Case 1-5 loading supports demonstration; automated evaluation compares actuals with separate targets. No document upload/content extraction, live insurer integration or final claim actions are implemented.

**Environment:** Python 3.13.9/macOS arm64; Ollama 0.40.19/qwen3:8b Q4_K_M; context 16,384/output 4,096, temperature 0, thinking off; prompts v7/reliability 3.1.0. R1 records full identity/settings; future results may vary.

### Reproducibility and delivered evidence

README covers pinned setup and the key-free example. Separate weights are about 5.2 GB; installation needs internet, inference is local. A fresh environment without shared site packages installed all 62 pins and passed 368 tests. Separate case-3 inference, temporary UI health and installed-wheel checks passed; they do not extend the frozen benchmark.

```text
.venv/bin/python -m claim_triage triage --case data/cases/case_3.json
.venv/bin/python -m streamlit run streamlit_app.py
.venv/bin/python evaluation/build_results_report.py --check
```

Use separate server terminals; CLI exit 0 means complete, 5 degraded. The report check is offline. Source, prompts, README, results, limitations and design are delivered; authoring libraries are optional. The frozen December-2 ZIP retains the prior design; refresh it before submission.

| Priority / phase | Improvement and exit evidence |
|---|---|
| Submission usability | Clearly separate general claim review from demo/configuration controls. Current UI still combines them; any change needs UI checks and an updated package. |
| Correctness first | Fix recall/cause abstention, misleading uncertainty/remarks, Standard verification wording and conservative context/guard handling; rerun the suite and independent prose review. |
| Business validation | Confirm territory, report adequacy and threshold/precedence; annotate a held-out corpus, collect officer agreement/overrides and establish a manual baseline. |
| Controlled expansion | Keep metadata now. Later evaluate text-PDF extraction with quoted pages and officer confirmation, then separate OCR/photo capabilities. Add secure integrations, retention, load tests, monitoring and rollback before a pilot. |

### Evidence index - paths relative to the project root

| Ref | Source |
|---|---|
| R1 | reports/test_results.md and .json; actual outputs, metrics and immutable batch links |
| R2 | README.md; docs/submission_guide.md; prompts/README.md |
| R3 | docs/assumptions.md; policy/policy_rules.md; packaged policy_rules.json |
| R4 | docs/evaluation.md; reports/evaluation/prose_review.json and comparison.json |
| R5 | docs/llm_integration.md; docs/data_contracts.md; src/claim_triage/ |
| R6 | docs/limitations.md; reports/submission/verification.json; design revision review |

Source: assignment page 4, section 3.1; R1-R6. Proposed improvements are not delivered capabilities. No new model calls or paid requests were made for this revision.
