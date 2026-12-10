# Final assignment requirements review

Reviewed 2 December 2026 against the eight-page assignment and the finalized user interpretations. This is a deliverable/compliance review, not certification of production accuracy. The source PDF fingerprint and 21 policy-text checks are recorded in [requirements_checks.json](requirements_checks.json). The assignment's contents-page numbering differs from its actual final section, **10. Candidate Instructions**; the actual sections are used.

## Required deliverables - assignment sections 3 and 8

| Requirement | Evidence | Assessment |
|---|---|---|
| 5-8 page solution design | [Eight-page PDF](../../docs/solution_design.pdf), [editable content](../../docs/solution_design.md), [visual/build verification](../design/verification.json) | Delivered: eight A4 pages including title area; all pages rendered and individually inspected. |
| Runnable prototype accepting at least one claim | [CLI](../../src/claim_triage/cli.py), [Streamlit launcher](../../streamlit_app.py), [clean-install verification](verification.json) | Delivered: fresh environment, full offline suite, actual local CLI and temporary UI startup verified. |
| README: setup, dependencies, running, assumptions, model and limitations | [README](../../README.md), [assumptions](../../docs/assumptions.md), [limitations](../../docs/limitations.md) | Delivered; distinguishes code defaults from supplied local configuration and offline checks from inference. |
| Actual prompt templates or logic | [Prompt index](../../prompts/README.md), packaged interpretation/explanation v7 | Delivered: full trusted policy, separate untrusted input, structured drafts, code-owned decisions and bounded fallback. |
| At least three supplied cases with input, output and candidate assessment; all five preferred | [Results report](../test_results.md), [full snapshots/metrics](../test_results.json) | Delivered for all five plus Standard path; every repeat retained. Case 2 is explicitly degraded, and incomplete/risky judgments are preserved. |
| Limitations, risks and future improvements | [Limitations/roadmap](../../docs/limitations.md), design pages 7-8 | Delivered; no production, calibration, security, business-savings or zero-total-cost claim. |

## All eleven design topics - assignment section 3.1

| Required topic | Design pages |
|---|---|
| Business problem, pain points, users and expected value | 1 |
| Target users and user journey | 1-2 |
| AI use case, inputs/outputs, scope, boundaries and success criteria | 2 |
| Conceptual solution/process | 3 |
| Technical architecture: UI, backend, LLM, data, logging, integrations | 4 |
| Model and technique selection, including RAG/rule tradeoffs | 3, 8 |
| Data requirements and quality | 2, 5 |
| Prompting/grounding, workflow, schemas, guardrails and fallback | 3, 5 |
| Evaluation, criteria, review and error analysis | 6 |
| Hallucination, privacy/security, explainability/audit, cost/latency and operations | 7 |
| MVP scope and roadmap | 2, 8 |

The PDF contains vector officer-workflow, hybrid-processing and local-architecture diagrams. It includes the actual seven-field theft output, actual repeated results, and measured latency/usage/cost scope. Original source rules remain separate from all 12 accepted interpretations.

## Prototype and expected output - sections 3.2, 4, 5 and 6

| Requirement | Evidence / result |
|---|---|
| Accept a claim case | Input JSON and editable form; all five inputs validate from the clean install. |
| Use supplied policy context | All 21 original rule fragments match the assignment's recorded PDF pages and source SHA-256. Packaged registry has 12 separately versioned user interpretations. |
| Structured prompting, role/task/output instructions and guardrails | Actual v7 templates and provider wire contracts; exact pointers/quotes plus targeted validation, without claiming general entailment. |
| Seven exact headings | Claim Summary; Initial Coverage Assessment; Missing Information; Risk Flags; Recommended Routing; Reasoning; Confidence Level. CLI rendering and enums checked; extra score/rationale/remarks are supplemental. |
| Coverage/routing/confidence enums | Four permitted coverage values, four specified routing paths and High/Medium/Low labels, with agreed 3/2/1 scores. |
| Initial triage only | Human final decisions, no approval/payment/settlement calculation, live insurer integration or automatic customer communication. |
| Unknown or incomplete evidence | Explicit follow-up and uncertainty; unknown reason is not invalid and unknown history is not zero. Recoverable failures are visibly degraded Low/1; hard errors stay errors. |
| Failure handling and explainability | Bounded attempts, application-owned citations, metadata/status, audit exports and separate actual/simulated evidence. |

Behavior is **implemented with residual quality limitations**. Matching policy fields does not prove every generated statement correct. The frozen model batch has 41/41 policy matches, 33/41 exact extractions, 35 completed/6 degraded results, and 27/41 combined targeted passes. Omitted facts, inferred causes, accepted-prose defects and conservative rejections remain disclosed. The assignment does not prescribe a numerical accuracy threshold, and this review does not relabel those defects as success.

## Supplied cases and accepted interpretations

| Case / rule | Verified outcome or interpretation |
|---|---|
| Case 1 | License and incident report provided; exactly third-party contact and third-party vehicle damage evidence requested. Structured involvement preserves correct gaps despite omitted narrative observation. |
| Case 2 | Illegal-racing exclusion, complete applicable documents and Rejection review retained. All final repeated explanations degrade safely; they remain actual failures, not replaced by an older successful smoke. |
| Case 3 | Only police report requested, Manual review, and explicit theft-photo waiver remark. New clean-install smoke also completes with this exact gap. |
| Case 4 | Four prior claims/12 months, severe damage and one unclear photo preserved; request clearer evidence and refer for Fraud review. No proven-fraud assertion. Unsupported narrative cause and empty-remarks prose remain limitations. |
| Case 5 | Mocked dates exactly 45 days apart, routine documents complete, reason absent and validity unknown. Ask the reason; agreed Manual-review default fits the brief's Manual/Rejection allowance. |
| Report and theft-photo interpretations | Police report satisfies incident report; theft photos can be waived with a remark, not a missing item/risk/confidence penalty. |
| History trigger | Default 3 prior submitted claims in 12 calendar months anchored to submission, excluding current; positive configurable threshold, boundary/leap/current/override tests. Independent severe/weak-evidence referral remains. |
| Routing and unknowns | Rejection > Fraud > Manual > Standard, preserving secondary flags. No invented territory or annualized history. Ordinary discrepancies differ from supported material fraud indicators. |
| Synthetic completion | Labeled fixture-only background, separate original summaries/expectations; new runtime claims are not silently completed. |
| Standard path | Complete extra collision case repeatedly returns Standard processing. Its wording implying verification is unnecessary is explicitly disclosed as a prose defect. |

## Candidate instructions - actual section 10

| Instruction | Review |
|---|---|
| No real customer/confidential data | Inputs/results use supplied scenario text and labeled synthetic IDs/background; no live insurer records or private customer source is connected. |
| No keys or secrets in submission | Source-derived allowlist, private-path exclusions, credential-shaped-content scanning, exact configured-secret comparison and archive manifest/integrity checks. The key-free example is included, private `.env` is excluded. Finite scanning is not a universal security certification. |
| State assumptions | Canonical interpretations, assumptions register, fixture provenance, README and design all distinguish source rules from prototype choices. |
| Human officer final decision maker | All 41 benchmark outputs and the new clean smoke retain `human_review_required=true`; no final claim-action integration exists. |
| Explain incomplete/uncertain information and follow-up | Implemented in contracts/rules/prompts/fallback and examples; known extraction/prose exceptions remain explicitly reported and prevent a production-readiness claim. |
| Submit by agreed deadline | Package prepared before 11 December 2026. The user must transmit it through their required channel; no external submission, publication or claim of receipt is made. |

## Final verification boundaries

The fresh Python 3.13.9/macOS arm64 environment downloaded all 62 pinned dependencies, installed extracted source without system-site packages, and passed 368 offline tests. The new local case-3 smoke uses two generation requests, completes with exit 0, takes 21.686 seconds of pipeline time and reports 5,595 tokens. This smoke is **not added** to the frozen 41-workflow/281,207-token benchmark. Temporary Streamlit health and isolated installed-wheel resources/fallback also pass. Model weights/runtime remain external; no paid provider calls were made.

The final ZIP has a discoverable root design copy, README/START_HERE and a per-file SHA-256 manifest. Design verification and earlier documentation/evaluation records remain historical snapshots; the final archive manifest identifies delivered bytes. The package is prepared locally for user review/submission, not externally sent.
