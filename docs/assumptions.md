# Assumptions and interpretation register

Submission documentation, 2 December 2026. This register describes the implemented prototype; it adds no insurer terms or external insurance-law tests. The [policy reference](../policy/policy_rules.md) preserves the assignment's source wording and PDF pages. The canonical versioned registry is [policy_rules.json](../src/claim_triage/resources/policy_rules.json): 21 source rules, 12 separately labeled user-confirmed interpretations. `python -m claim_triage check-policy` validates that registry offline.

## Assignment scope

The supplied policy covers accidental collision, theft, fire, flood and third-party property damage. Its exclusions concern alcohol/drugs, illegal racing, intentional damage, incidents outside permitted geography, and filing more than 30 days late without a valid reason. The source also supplies document requirements and initial routing directions. The assistant performs initial triage only; a human officer retains final decisions. All submitted data is synthetic, no credentials belong in the package, and incomplete information needs explicit follow-up.

The actual final assignment section is **10. Candidate Instructions**, despite the contents-page numbering mismatch. The agreed deadline is **11 December 2026**, with a package-ready target of 10 December. Python is permitted. The user chose local Ollama `qwen3:8b` and no paid verification. The [eight-page design PDF](solution_design.pdf) is complete in step 13; this register supports that deliverable.

## User-confirmed interpretations

| Registry ID | Implemented interpretation | Consequence for review |
|---|---|---|
| INT-01 | A submitted police report also satisfies the incident-report requirement. Preserve its actual type and deduplicate the request. | For theft lacking both, request one police report; report-content verification is future work. |
| INT-02 | Theft damage photos may be skipped, with an explanatory remark. A police report remains required. | Waived-photo absence is not a missing item, independent risk flag or confidence penalty. |
| INT-03 | Third-party contact information and evidence of the third party's vehicle damage are independent requirements. | Customer-only photos do not meet the other vehicle's requirement. Metadata explicitly covering both vehicles may meet both; unknown subject needs clarification. No filename convention is required. |
| INT-04 | A missing late reason is unknown, not invalid. For delay >30 days, ask the reason and obtain officer assessment of validity. | Default Manual review while validity is unknown; an explicitly established invalid reason supports Rejection review. Exactly 30 days does not trigger this exclusion. |
| INT-05 | Repeated claims means at least **3 prior submitted claims** in a rolling **12 calendar months**, anchored to current submission and **excluding the current claim**. | `REPEATED_CLAIMS_THRESHOLD` is configurable and recorded. Do not annualize a 24-month count or replace unknown history with zero. |
| INT-06 | Route precedence is Rejection review, then Fraud review, then Manual review, then Standard processing. | Retain secondary flags. Missing documents alone do not establish fraud. |
| INT-07 | Ordinary unresolved discrepancies use Manual review; supported material story inconsistency or suspicious pattern may trigger Fraud review. Severe damage with weak evidence is independent of history threshold. | Raising the threshold need not remove an independently supported fraud-review referral. Ordinary conflict is not automatically fraud. |
| INT-08 | The permitted territory is not supplied; do not invent borders. | An established outside-geography fact supports the exclusion. Unknown/conflicting geography requires clarification and cannot establish a geographic exclusion or Standard processing. |
| INT-09 | Unknown event type gives Cannot determine; missing or conflicting material information needs follow-up, subject to independently supported specialist routing. | Coverage and routing are distinct. Cause/type disagreements do not authorize silently choosing the more convenient fact. |
| INT-10 | Check all applicable requirements against actual input. Submission metadata does not verify contents, authenticity or adequacy. Synthetic backgrounds preserve intentional gaps and provenance; runtime claims are never silently completed. | Report every gap; explicitly unclear evidence is submitted but inadequate, prompting clearer evidence rather than unrelated routine documents. |
| INT-11 | Confidence means AI assessment confidence: High/3, Medium/2, Low/1, with rationale. | It is ordinal and uncalibrated. Clear missing-document referral can be confident; explicit degraded output is Low/1. |
| INT-12 | A human claim officer retains final authority. | Routes, coverage labels and confidence are advisory; the application performs no approval, final denial, payment or customer notification. |

These are summaries; the canonical registry controls exact wording and source-rule links. Source and interpretation versions are distinct, and each run records registry/effective-policy fingerprints and the applied threshold. Numeric threshold three, report equivalence, photo waiver and precedence are accepted prototype interpretations, not numerical or operational details invented as source-policy quotations.

## Fixture assumptions

The user authorized completed synthetic background so the short supplied scenarios test their intended distinctions. Full field provenance and original summaries remain in [the scenario artifacts](scenarios.md). Expected answers remain separate from runtime inputs; loading a fixture never loads its golden output into the model.

| Input | Intentional distinction; unrelated background completed synthetically |
|---|---|
| Case 1 | Parked customer vehicle hit by another car; only third-party contact and third-party vehicle damage evidence are missing. Driving license, incident report and customer photos are provided. |
| Case 2 | Illegal racing with otherwise complete applicable documents. |
| Case 3 | Theft with only the police report missing; absent damage photos produce the accepted waiver remark. |
| Case 4 | Severe front-end damage, exactly one unclear photo, four prior claims in 12 months; structured collision background and other documents supplied. The narrative itself does not establish collision cause. |
| Case 5 | Flood with mocked dates exactly 45 days apart, complete routine documents, no supplied late reason and unknown validity. Manual review follows the agreed default; the brief also permits Rejection review. |
| Additional Standard path | Clear collision narrative, known complete applicable inventory, timely dates, explicit scoped zero history and in-territory background. |

Synthetic completion applies to these fixtures, not to new claims entered in the UI/CLI. New unknowns are not filled with zero claims, complete documents, invented dates or assumed coverage. Dated history and aggregate scoped counts must satisfy the input contract; the runtime does not retrieve insurer/customer records.

## Technical boundaries

- **Evidence:** only JSON/form text and document metadata/descriptions are evaluated. No attachments, image inspection, OCR, identity checking, report authenticity or external insurer lookup is implemented.
- **Division of work:** narrative extraction does not receive structured defaults/history. Python owns dates, document checks, history arithmetic, coverage and routes. The model explains checked findings. Exact quotes and pointers establish provenance, not semantic proof.
- **Provider:** native local Ollama chat with schema-constrained output, temperature zero, thinking disabled, 16,384 context and 4,096 output budget. The local CLI/UI reject remote-provider selection and have no automatic paid fallback.
- **Confidence and failure:** AI confidence is not calibrated. Each phase shares one retry/correction slot, at most four attempts overall. Recoverable failure is explicitly degraded, not a normal completed result; unsupported Standard processing is downgraded to Manual review.
- **Costs and benefits:** local API fees are zero for the recorded loopback batch. Energy, hardware, labor, total operating cost, officer time savings and business benefit were not measured.
- **Reproducibility:** the verified dependency environment is Python 3.13.9/macOS arm64. Runtime/model identity, settings, hashes and actual outputs are recorded; a mutable model tag and temperature-zero setting do not guarantee identical future wording or latency.

Review [actual results](../reports/test_results.md) and [limitations](limitations.md) before inferring readiness from correct policy fields. Future changes to these assumptions require a versioned registry/fixture/expectation update and a new evaluation batch; preserve prior evidence.
