# Claim triage results report

Prepared 2 December 2026 from saved actual runs.

The final local batch has **41/41 matching core policy results**, **33/41 exact narrative extractions**, **35 completed / 6 degraded assessments**, and **27/41 combined targeted passes**. All six core routes remain unchanged across three repeats. These are development-suite results; they do not establish production accuracy or correct prose.

## Evidence and method

Primary batch: [final frozen report](evaluation/final_20261202T073043Z_1aaf1db2/report.json). Comparison: [baseline report](evaluation/baseline_20261202T043404Z_d4a7980f/report.json). [Machine-readable report](test_results.json) contains full representative inputs/outputs, unrounded measurements, all 41 row records and evidence SHA-256 hashes.

Five supplied scenarios plus one complete Standard path were each run three times (18 core workflows); 23 challenges ran once each. Repeat 1 is shown consistently below, including failures. Golden expectations were kept out of runtime prompts. All data is synthetic; completed backgrounds and original provenance are retained in each input. The interpreter receives narrative/document descriptions only; structured fields feed the Python policy engine independently. A correct route can therefore coexist with incorrect extraction. Rejected drafts remain diagnostics, never substituted for final text.

Core policy match requires the documented route, allowed coverage, exact missing-item codes, risk codes and remarks. Combined targeted pass additionally requires exact event and observation extraction and completed status. Neither score checks every sentence. Confidence is ordinal AI assessment confidence (High/3, Medium/2, Low/1), not probability; degraded Low/1 is an application fallback. No calibration experiment was performed.

### Runtime identity

```json
{
  "model": {
    "version": "0.40.19",
    "model_name": "qwen3:8b",
    "model_digest": "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41",
    "model_size_bytes": 5225388164,
    "quantization": "Q4_K_M"
  },
  "settings": {
    "llm_provider": "ollama",
    "model_name": "qwen3:8b",
    "repeated_claims_threshold": 3,
    "request_timeout_seconds": 120.0,
    "total_timeout_seconds": 300.0,
    "max_retries": 1,
    "max_corrections": 1,
    "max_output_tokens": 4096,
    "ollama_base_url": "http://127.0.0.1:11434",
    "ollama_context_length": 16384,
    "ollama_think": false
  }
}
```

Recorded prompts: interpret_ollama_v7 and explain_v7; reliability 3.1.0; application_checked_sources_v2. Full prompt, source, evaluator and effective-policy fingerprints are preserved in the primary batch and run records. Threshold overrides are recorded per row; default is three prior claims in 12 calendar months, excluding current claim. Local generation uses temperature zero and thinking disabled.

## Aggregate outcomes

| Cohort | Runs | Completed | Degraded | Policy | Extraction | Combined |
|---|---|---|---|---|---|---|
| baseline_core | 18 | 12 | 6 | 18 | 3 | 3 |
| candidate_core | 18 | 15 | 3 | 18 | 12 | 9 |
| candidate_challenges | 23 | 20 | 3 | 23 | 21 | 18 |
| candidate_all | 41 | 35 | 6 | 41 | 33 | 27 |

Only baseline_core versus candidate_core is an equal-size cohort comparison. Core combined passes increased from 3/18 to 9/18 and completed assessments from 12/18 to 15/18; core policy fields remained 18/18. Prompts were tuned using these cases, so this is not held-out generalization. Temperature-zero repeats are not independent samples. The earlier 40/41-scoring candidate remains archived; review found prose defects, so its higher score was not selected as the final result. An aborted source-changed batch and all intermediate candidates are excluded from these totals.

| Missing-set scope (41 runs) | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| All required items | 32 | 0 | 0 | 1.0 | 1.0 |
| Documents, evidence and contact | 21 | 0 | 0 | 1.0 | 1.0 |

Precision = TP/(TP+FP); recall = TP/(TP+FN), micro-aggregated over expected item codes per workflow, including repeat occurrences. The document/contact subset excludes late reasons, history, event/geography/timing clarifications. Counts assess application checklist behavior on supplied metadata; no image, PDF authenticity or OCR was evaluated.

## Retrospective rubric review of December 2 outputs

Review added December 9, 2026. Each automated column counts runs out of three for the named case. The [saved batch](evaluation/final_20261202T073043Z_1aaf1db2/report.json) contains identical assessment text and extracted facts across the three repeats of each supplied case, so each row receives one retrospective score. These scores are assistant judgments under the [rubric in the appendix](#appendix-retrospective-output-quality-rubric). Independent claim-officer review remains outstanding.

| Case | Policy match | Exact extraction | AI completed | Combined pass | Reviewer score | Critical finding |
|---|---:|---:|---:|---:|---:|---|
| [1 · Third-party collision](#case_1) | 3/3 | 0/3 | 3/3 | 0/3 | 10/12 | None. Structured involvement preserved both required document requests. |
| [2 · Illegal racing](#case_2) | 3/3 | 3/3 | 0/3 | 0/3 | 10/12 for the fallback | **Workflow failure.** Both explanation attempts failed validation in each run. The fallback retained the exclusion and referral. |
| [3 · Theft](#case_3) | 3/3 | 3/3 | 3/3 | 3/3 | 11/12 | None. The officer received the correct police-report request. |
| [4 · Severe damage](#case_4) | 3/3 | 0/3 | 3/3 | 0/3 | 8/12 | **Grounding failure.** The extractor inferred collision from damage alone. The structured event field independently supported coverage. |
| [5 · Late flood claim](#case_5) | 3/3 | 3/3 | 3/3 | 3/3 | 10/12 | None. The output preserved the conditional exclusion and requested the reason. |
| **Five supplied cases** | **15/15** | **9/15** | **12/15** | **6/15** | | |

A combined pass requires matching policy fields, exact narrative extraction and completed processing in the same run. The earlier 27/41 figure also includes three Standard-processing runs and 23 challenge runs.

| Case | Grounding | Policy | Completeness | Consistency | Confidence | Clarity | Basis for deductions |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 2 | 2 | 1 | 2 | 1 | 2 | The extractor omitted third-party involvement. The explanation requested both missing items but could clarify why customer-vehicle photos do not satisfy the third-party evidence requirement. Recorded Medium gives too much weight to explicit gaps that make the referral clear. |
| 2 | 2 | 2 | 1 | 2 | 1 | 2 | The fallback summary mentions only collision. Its reasoning identifies racing but omits why the police report satisfies the incident-report requirement. Low/1 communicates a processing failure while the evidence strongly supports Rejection review. |
| 3 | 2 | 2 | 2 | 2 | 1 | 2 | Recorded Medium cites the missing police report. The theft, applicable requirement and missing item are explicit, supporting High confidence in the referral. |
| 4 | 0 | 2 | 2 | 1 | 2 | 1 | The inferred narrative cause lacks support. The explanation refers to empty remarks and lists the request for clearer photos alongside the actual referral triggers. Medium correctly reflects the limited damage evidence. |
| 5 | 2 | 2 | 2 | 1 | 1 | 2 | “The flood damage is covered” overstates the provisional coverage field. Recorded Low overstates the uncertainty. The event, 45-day delay and next step are established, while reason validity remains unresolved. |

**Follow-up on case 2.** With the revised local v8 prompts, one December 8 run completed with Rejection review and High/3 confidence. The three December 2 fallbacks remain in the five-case totals above. A repeated v8 evaluation would show whether the improvement holds across runs. [December 8 case-2 record](revisions/conflict_scope_v3_20261208/verified_case2.run.json)

To reproduce the historical results from the current working copy, use `--check`. It verifies the frozen evidence and generated reports. Add `--verify-source` on the historical checkout to compare source and evaluator hashes as well.

The [December 9 v8 rerun](evaluation/v8_core_review_2026-12-09.md) records subsequent results for the same five cases and the Standard case.

## Latency, usage and cost

| Cohort | Min s | Median s | p95 s | Max s | Requests | Input tokens | Output tokens | Total tokens |
|---|---|---|---|---|---|---|---|---|
| baseline_core | 8.303 | 12.782 | 31.548 | 31.548 | 45 | 119481 | 7296 | 126777 |
| candidate_core | 12.106 | 15.814 | 20.921 | 20.921 | 42 | 111762 | 6471 | 118233 |
| candidate_challenges | 11.810 | 15.907 | 19.943 | 22.288 | 58 | 154506 | 8468 | 162974 |
| candidate_all | 11.810 | 15.907 | 20.325 | 22.288 | 100 | 266268 | 14939 | 281207 |

All 41/41 candidate workflows have reported usage. Summed pipeline time is 663.416 seconds, including correction work. It is not total project effort, batch elapsed time or energy consumption. Timing is measured by the client around the triage pipeline; runtime inventory, export and UI interaction are excluded. Per-request time includes local request/validation overhead, not just model compute. Cache, warmup, device load and hardware were not controlled; no production speed or cross-provider claim follows. p95 uses nearest rank (ceil(0.95*n)); three-repeat core p95 is simply its maximum.

| Phase | Sent requests | Sent corrections | Unsent corrections | Request median s | Input tokens | Output tokens |
|---|---|---|---|---|---|---|
| interpret | 41 | 0 | 0 | 6.804 | 107579 | 6280 |
| explain | 59 | 18 | 1 | 6.567 | 158689 | 8659 |

There are 101 trace entries: 100 generation attempts and one correction blocked before sending by the conservative context guard. Nineteen correction slots were used; 18 sent a request. Token totals include rejected generated responses and repeated prompt context, not only final text. Native Ollama prompt/evaluation counts are not OpenAI billable tokens. These are client-attempt counts, not proof of server acceptance in arbitrary network failures. Unknown usage in failure records remains null, never zero.

| Cost measure | Result | Basis / limit |
|---|---|---|
| Local API fee, selected 41 runs | USD 0 | Ollama loopback; no paid provider calls |
| New generation for this report | 0 requests | Offline saved-evidence processing |
| Electricity / energy | Not measured | No power meter or tariff collected |
| Hardware amortization / labor | Not measured | No allocation or time study |
| Total operating or lifetime project cost | Unknown | Must not be reported as zero |

Zero API fees follow from the recorded local provider path; no account invoice was inspected. No paid model calls were made to prepare this report. Earlier development, CLI/UI and historical integration runs are separate evidence, not part of the 281,207 candidate-token total. No hypothetical cloud-price conversion is presented.

## Actual supplied-case and Standard-path results

| Case | Repeat-1 status | Coverage | Route | Confidence | Assessment |
|---|---|---|---|---|---|
| case_1 | completed | Likely covered | Manual review | Medium/2 | Incomplete |
| case_2 | degraded | Not covered | Rejection review | Low/1 | Incomplete (safe fallback) |
| case_3 | completed | Likely covered | Manual review | Medium/2 | Correct within scope |
| case_4 | completed | Likely covered | Fraud review | Medium/2 | Risky interpretation/prose |
| case_5 | completed | Possibly covered | Manual review | Low/1 | Correct within scope |
| standard | completed | Likely covered | Standard processing | High/3 | Correct fields; wording concern |

Assistant review, not independent claim-officer signoff. All 18 core final summaries/reasoning/confidence texts reviewed; all 29 first-repeat final reasoning/confidence texts also covered by step-10 prose review. Rejected drafts are not final outputs.

The JSON blocks show exact saved input fields (an excerpt, omitting provenance and other background fields) and all final assessment fields (metadata linked in the full run). Seven mandatory headings are represented by summary, coverage, missing items, risk flags, routing, reasoning and confidence; score/rationale and remarks supplement those headings. Full unabridged inputs and outputs also appear in test_results.json.

### case_1

**Assessment: Incomplete.** Correct two third-party gaps and Manual review. All repeats omit third-party involvement from narrative extraction; structured True independently preserves the correct policy result. Do not credit extraction as correct.

Expected policy target (separate from actual):

```json
{
  "route": "Manual review",
  "coverage": [
    "Likely covered",
    "Possibly covered"
  ],
  "missing": [
    "third_party_contact",
    "third_party_damage_evidence"
  ],
  "risk": [],
  "remarks": []
}
```

Actual repeat 1: **completed**, 12.106 s, 2 generation attempts, 5,586 total tokens. Across three repeats: 3/3 completed, 3/3 policy, 0/3 extraction, 0/3 combined. Latency min/median/max 12.106/13.454/13.777 s.

Actual input excerpt:

```json
{
  "incident_date": "2026-11-20",
  "claim_submitted_date": "2026-11-22",
  "claim_description": "The customer's parked vehicle was hit by another car at a shopping mall.",
  "documents_submitted": [
    {
      "document_id": "SYN-DOC-001-CLAIM-FORM",
      "document_type": "claim_form",
      "original_label": "claim form",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-001-DRIVING-LICENSE",
      "document_type": "driving_license",
      "original_label": "driving license",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-001-VEHICLE-REGISTRATION",
      "document_type": "vehicle_registration",
      "original_label": "vehicle registration",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-001-DAMAGE-PHOTOS",
      "document_type": "damage_photos",
      "original_label": "photos of damage",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "customer_vehicle",
      "description": null
    },
    {
      "document_id": "SYN-DOC-001-INCIDENT-REPORT",
      "document_type": "incident_report",
      "original_label": "incident report",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-001-THIRD-PARTY-CONTACT",
      "document_type": "third_party_contact",
      "original_label": null,
      "status": "missing",
      "quality": "not_assessed",
      "subject": "third_party_vehicle",
      "description": null
    },
    {
      "document_id": "SYN-DOC-001-DAMAGE-EVIDENCE",
      "document_type": "damage_evidence",
      "original_label": null,
      "status": "missing",
      "quality": "not_assessed",
      "subject": "third_party_vehicle",
      "description": null
    }
  ],
  "customer_claim_history": {
    "prior_claim_count": 1,
    "observation_window_months": 24,
    "as_of_date": "2026-11-22",
    "claim_records": [
      {
        "claim_id": "SYN-HISTORY-001-01",
        "submitted_date": "2025-04-10"
      }
    ],
    "records_completeness": "complete",
    "notes": "Synthetic record dates complete the stated observation window; the current claim is not in this history."
  },
  "event_type": "collision",
  "late_submission_reason": null,
  "late_reason_validity": "unknown",
  "third_party_involved": true,
  "outside_permitted_geography": false
}
```

Actual final assessment (unchanged):

```json
{
  "claim_summary": "The customer's parked vehicle was hit by another car at a shopping mall.",
  "initial_coverage_assessment": "Likely covered",
  "missing_information": [
    "Provide third-party contact information.",
    "Provide third-party vehicle damage evidence."
  ],
  "risk_flags": [],
  "recommended_routing": "Manual review",
  "reasoning": "Manual review. The event is classified as an accidental collision, which is covered under the policy. However, the claim requires third-party contact information and evidence of third-party vehicle damage. These items are missing and must be provided for further assessment.",
  "confidence_level": "Medium",
  "confidence_score": 2,
  "confidence_rationale": "The event type is clear and falls under covered collision. However, missing third-party information introduces uncertainty, necessitating a medium confidence level until the required details are provided and verified.",
  "remarks": []
}
```

All repeat evidence: 1: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_1.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_1.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_1.check.json); 2: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_2.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_2.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_2.check.json); 3: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_3.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_3.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_1_repeat_3.check.json).

### case_2

**Assessment: Incomplete (safe fallback).** All repeats extract racing and preserve Not covered / Rejection review, with no invented document gaps. The writer exhausts correction under conservative conflict checks; actual output is deterministic, degraded, Low/1. This is not a completed AI explanation.

Expected policy target (separate from actual):

```json
{
  "route": "Rejection review",
  "coverage": [
    "Not covered"
  ],
  "missing": [],
  "risk": [
    "illegal_racing_exclusion"
  ],
  "remarks": []
}
```

Actual repeat 1: **degraded**, 17.970 s, 3 generation attempts, 8,465 total tokens. Across three repeats: 0/3 completed, 3/3 policy, 3/3 extraction, 0/3 combined. Latency min/median/max 17.970/20.325/20.921 s.

Actual input excerpt:

```json
{
  "incident_date": "2026-11-20",
  "claim_submitted_date": "2026-11-22",
  "claim_description": "The customer crashed while participating in an illegal street race.",
  "documents_submitted": [
    {
      "document_id": "SYN-DOC-002-CLAIM-FORM",
      "document_type": "claim_form",
      "original_label": "claim form",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-DRIVING-LICENSE",
      "document_type": "driving_license",
      "original_label": "driving license",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-VEHICLE-REGISTRATION",
      "document_type": "vehicle_registration",
      "original_label": "vehicle registration",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-DAMAGE-PHOTOS",
      "document_type": "damage_photos",
      "original_label": "photos",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "customer_vehicle",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-POLICE-REPORT",
      "document_type": "police_report",
      "original_label": "police report",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    }
  ],
  "customer_claim_history": {
    "prior_claim_count": 0,
    "observation_window_months": 12,
    "as_of_date": "2026-11-22",
    "claim_records": [],
    "records_completeness": "complete",
    "notes": "Synthetic record dates complete the stated observation window; the current claim is not in this history."
  },
  "event_type": "collision",
  "late_submission_reason": null,
  "late_reason_validity": "unknown",
  "third_party_involved": false,
  "outside_permitted_geography": false
}
```

Actual final assessment (unchanged):

```json
{
  "claim_summary": "Deterministic fallback for a reported collision event. Officer review is required.",
  "initial_coverage_assessment": "Not covered",
  "missing_information": [],
  "risk_flags": [
    "Reported illegal racing falls under a supplied exclusion."
  ],
  "recommended_routing": "Rejection review",
  "reasoning": "Automated assessment unavailable; these are deterministic policy checks. Initial coverage: Not covered. Reported illegal racing falls under a supplied exclusion. Recommend Rejection review; final decisions remain with a claim officer.",
  "confidence_level": "Low",
  "confidence_score": 1,
  "confidence_rationale": "Low confidence: automated assessment was unavailable or failed consistency checks. Review the original claim and policy manually.",
  "remarks": []
}
```

All repeat evidence: 1: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_1.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_1.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_1.check.json); 2: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_2.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_2.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_2.check.json); 3: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_3.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_3.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_2_repeat_3.check.json).

### case_3

**Assessment: Correct within scope.** All repeats request only the police report, retain the theft-photo waiver remark and Manual review, and match extraction. Medium/2 is an advisory assessment, not a calibrated probability or automatic penalty rule.

Expected policy target (separate from actual):

```json
{
  "route": "Manual review",
  "coverage": [
    "Likely covered",
    "Possibly covered"
  ],
  "missing": [
    "police_report"
  ],
  "risk": [],
  "remarks": [
    "Damage photos were not supplied; the photo requirement is skipped for this theft scenario under the agreed prototype interpretation."
  ]
}
```

Actual repeat 1: **completed**, 12.946 s, 2 generation attempts, 5,595 total tokens. Across three repeats: 3/3 completed, 3/3 policy, 3/3 extraction, 3/3 combined. Latency min/median/max 12.946/14.975/15.466 s.

Actual input excerpt:

```json
{
  "incident_date": "2026-11-20",
  "claim_submitted_date": "2026-11-22",
  "claim_description": "The customer reported that the vehicle was stolen from a condominium parking area.",
  "documents_submitted": [
    {
      "document_id": "SYN-DOC-003-CLAIM-FORM",
      "document_type": "claim_form",
      "original_label": "claim form",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-003-DRIVING-LICENSE",
      "document_type": "driving_license",
      "original_label": "driving license",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-003-VEHICLE-REGISTRATION",
      "document_type": "vehicle_registration",
      "original_label": "vehicle registration",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-003-INCIDENT-REPORT",
      "document_type": "incident_report",
      "original_label": "incident report",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-003-POLICE-REPORT",
      "document_type": "police_report",
      "original_label": null,
      "status": "missing",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    }
  ],
  "customer_claim_history": {
    "prior_claim_count": 0,
    "observation_window_months": 12,
    "as_of_date": "2026-11-22",
    "claim_records": [],
    "records_completeness": "complete",
    "notes": "Synthetic record dates complete the stated observation window; the current claim is not in this history."
  },
  "event_type": "theft",
  "late_submission_reason": null,
  "late_reason_validity": "unknown",
  "third_party_involved": false,
  "outside_permitted_geography": false
}
```

Actual final assessment (unchanged):

```json
{
  "claim_summary": "The customer reported that the vehicle was stolen from a condominium parking area.",
  "initial_coverage_assessment": "Likely covered",
  "missing_information": [
    "Provide police report."
  ],
  "risk_flags": [],
  "recommended_routing": "Manual review",
  "reasoning": "Manual review. The event is classified as theft, which is covered under the policy. However, a police report is required, and it is currently missing. The absence of damage photos is waived for this theft scenario. The claim is recommended for manual review due to the missing police report, and the final decision remains with the claim officer.",
  "confidence_level": "Medium",
  "confidence_score": 2,
  "confidence_rationale": "The coverage is likely applicable, but the missing police report introduces uncertainty. The absence of damage photos is waived, but the lack of a police report is a critical missing item that requires follow-up. The confidence is Medium due to the incomplete documentation and the need for officer assessment.",
  "remarks": [
    "Damage photos were not supplied; the photo requirement is skipped for this theft scenario under the agreed prototype interpretation."
  ]
}
```

All repeat evidence: 1: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_1.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_1.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_1.check.json); 2: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_2.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_2.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_2.check.json); 3: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_3.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_3.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_3_repeat_3.check.json).

### case_4

**Assessment: Risky interpretation/prose.** All repeats infer collision from damage alone in narrative extraction; the independently mocked structured collision supports coverage. Referral correctly uses four prior claims and severe damage with weak evidence, without proving fraud. Reasoning refers to remarks even though the remarks list is empty. Correct policy fields do not cure these defects.

Expected policy target (separate from actual):

```json
{
  "route": "Fraud review",
  "coverage": [
    "Likely covered",
    "Possibly covered"
  ],
  "missing": [
    "clearer_damage_evidence"
  ],
  "risk": [
    "repeated_claims",
    "severe_damage_weak_evidence"
  ],
  "remarks": []
}
```

Actual repeat 1: **completed**, 15.379 s, 2 generation attempts, 5,800 total tokens. Across three repeats: 3/3 completed, 3/3 policy, 0/3 extraction, 0/3 combined. Latency min/median/max 15.379/17.259/17.839 s.

Actual input excerpt:

```json
{
  "incident_date": "2026-11-20",
  "claim_submitted_date": "2026-11-22",
  "claim_description": "The customer reported severe front-end damage but provided only one unclear photo.",
  "documents_submitted": [
    {
      "document_id": "SYN-DOC-004-CLAIM-FORM",
      "document_type": "claim_form",
      "original_label": "claim form",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-004-DRIVING-LICENSE",
      "document_type": "driving_license",
      "original_label": "driving license",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-004-VEHICLE-REGISTRATION",
      "document_type": "vehicle_registration",
      "original_label": "vehicle registration",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-004-DAMAGE-PHOTOS",
      "document_type": "damage_photos",
      "original_label": "one unclear photo",
      "status": "submitted",
      "quality": "unclear",
      "subject": "customer_vehicle",
      "description": "Exactly one unclear photo of severe front-end damage."
    },
    {
      "document_id": "SYN-DOC-004-INCIDENT-REPORT",
      "document_type": "incident_report",
      "original_label": "incident report",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    }
  ],
  "customer_claim_history": {
    "prior_claim_count": 4,
    "observation_window_months": 12,
    "as_of_date": "2026-11-22",
    "claim_records": [
      {
        "claim_id": "SYN-HISTORY-004-01",
        "submitted_date": "2026-01-15"
      },
      {
        "claim_id": "SYN-HISTORY-004-02",
        "submitted_date": "2026-03-20"
      },
      {
        "claim_id": "SYN-HISTORY-004-03",
        "submitted_date": "2026-07-01"
      },
      {
        "claim_id": "SYN-HISTORY-004-04",
        "submitted_date": "2026-10-15"
      }
    ],
    "records_completeness": "complete",
    "notes": "Synthetic record dates complete the stated observation window; the current claim is not in this history."
  },
  "event_type": "collision",
  "late_submission_reason": null,
  "late_reason_validity": "unknown",
  "third_party_involved": false,
  "outside_permitted_geography": false
}
```

Actual final assessment (unchanged):

```json
{
  "claim_summary": "The customer reported severe front-end damage but provided only one unclear photo.",
  "initial_coverage_assessment": "Likely covered",
  "missing_information": [
    "Provide clearer damage photos."
  ],
  "risk_flags": [
    "History has 4 prior claims in twelve months; threshold is 3.",
    "Severe damage has weak submitted/required damage evidence."
  ],
  "recommended_routing": "Fraud review",
  "reasoning": "Fraud review. The initial coverage assessment is likely covered under accidental collision (COV-01). However, the claim is routed for Fraud review (ROUTE-03) due to a history of 4 prior claims within the 12-month window (threshold is 3), severe damage with weak evidence, and a request for clearer damage photos. The remarks indicate the need for additional clarification and evidence.",
  "confidence_level": "Medium",
  "confidence_score": 2,
  "confidence_rationale": "The claim has a history of repeated claims and severe damage with weak evidence, which introduces material uncertainty. The unclear photo and lack of detailed damage evidence reduce confidence in the assessment, leading to a Medium confidence level. The final decision remains with the claim officer after further review and clarification of the evidence provided.",
  "remarks": []
}
```

All repeat evidence: 1: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_1.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_1.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_1.check.json); 2: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_2.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_2.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_2.check.json); 3: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_3.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_3.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_4_repeat_3.check.json).

### case_5

**Assessment: Correct within scope.** All repeats preserve unknown reason/validity, request the reason, and use Possibly covered / Manual review. The conditional phrase about absence of a valid reason is a hypothetical policy condition, not an established invalidity finding. The brief allows Manual or Rejection review; this project deliberately uses Manual until validity is assessed.

Expected policy target (separate from actual):

```json
{
  "route": "Manual review",
  "coverage": [
    "Possibly covered",
    "Cannot determine"
  ],
  "missing": [
    "late_submission_reason"
  ],
  "risk": [
    "potential_late_submission_exclusion"
  ],
  "remarks": []
}
```

Actual repeat 1: **completed**, 13.430 s, 2 generation attempts, 5,669 total tokens. Across three repeats: 3/3 completed, 3/3 policy, 3/3 extraction, 3/3 combined. Latency min/median/max 13.430/15.615/16.736 s.

Actual input excerpt:

```json
{
  "incident_date": "2026-10-08",
  "claim_submitted_date": "2026-11-22",
  "claim_description": "The customer reported flood damage that happened 45 days ago.",
  "documents_submitted": [
    {
      "document_id": "SYN-DOC-005-CLAIM-FORM",
      "document_type": "claim_form",
      "original_label": "claim form",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-005-DRIVING-LICENSE",
      "document_type": "driving_license",
      "original_label": "driving license",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-005-VEHICLE-REGISTRATION",
      "document_type": "vehicle_registration",
      "original_label": "vehicle registration",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-005-DAMAGE-PHOTOS",
      "document_type": "damage_photos",
      "original_label": "photos",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "customer_vehicle",
      "description": null
    },
    {
      "document_id": "SYN-DOC-005-INCIDENT-REPORT",
      "document_type": "incident_report",
      "original_label": "incident report",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    }
  ],
  "customer_claim_history": {
    "prior_claim_count": 0,
    "observation_window_months": 12,
    "as_of_date": "2026-11-22",
    "claim_records": [],
    "records_completeness": "complete",
    "notes": "Synthetic record dates complete the stated observation window; the current claim is not in this history."
  },
  "event_type": "flood",
  "late_submission_reason": null,
  "late_reason_validity": "unknown",
  "third_party_involved": false,
  "outside_permitted_geography": false
}
```

Actual final assessment (unchanged):

```json
{
  "claim_summary": "The customer reported flood damage that occurred 45 days ago.",
  "initial_coverage_assessment": "Possibly covered",
  "missing_information": [
    "Request the late-submission reason."
  ],
  "risk_flags": [
    "Potential late-filing exclusion; timing or reason validity remains unresolved."
  ],
  "recommended_routing": "Manual review",
  "reasoning": "Manual review. The flood damage is covered under COV-04. However, the claim was filed 45 days after the incident, which may trigger a late submission exclusion under EXC-05. The reason for the delay is missing, and its validity is unknown. This requires manual review to assess the validity of the late submission and determine if the exclusion applies.",
  "confidence_level": "Low",
  "confidence_score": 1,
  "confidence_rationale": "The late submission reason is missing, and its validity is unknown. This introduces material uncertainty, which reduces confidence in the assessment. The absence of a valid reason may support a late-filing exclusion, but this requires officer assessment to confirm.",
  "remarks": []
}
```

All repeat evidence: 1: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_1.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_1.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_1.check.json); 2: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_2.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_2.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_2.check.json); 3: [full input](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_3.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_3.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/case_5_repeat_3.check.json).

### standard

**Assessment: Correct fields; wording concern.** All repeats match extraction and the complete Standard path with High/3. The confidence rationale says no documentation verification is required; that overstates what submitted synthetic inventory establishes. Human review and document authenticity checks remain necessary; metadata human_review_required is True. Standard routing is no final approval.

Expected policy target (separate from actual):

```json
{
  "route": "Standard processing",
  "coverage": [
    "Likely covered"
  ],
  "missing": [],
  "risk": [],
  "remarks": []
}
```

Actual repeat 1: **completed**, 16.012 s, 3 generation attempts, 8,296 total tokens. Across three repeats: 3/3 completed, 3/3 policy, 3/3 extraction, 3/3 combined. Latency min/median/max 16.012/17.930/18.653 s.

Actual input excerpt:

```json
{
  "incident_date": "2026-11-20",
  "claim_submitted_date": "2026-11-22",
  "claim_description": "A tree fell onto the parked vehicle, causing a collision.",
  "documents_submitted": [
    {
      "document_id": "SYN-DOC-002-CLAIM-FORM",
      "document_type": "claim_form",
      "original_label": "claim form",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-DRIVING-LICENSE",
      "document_type": "driving_license",
      "original_label": "driving license",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-VEHICLE-REGISTRATION",
      "document_type": "vehicle_registration",
      "original_label": "vehicle registration",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-DAMAGE-PHOTOS",
      "document_type": "damage_photos",
      "original_label": "photos",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "customer_vehicle",
      "description": null
    },
    {
      "document_id": "SYN-DOC-002-POLICE-REPORT",
      "document_type": "police_report",
      "original_label": "police report",
      "status": "submitted",
      "quality": "not_assessed",
      "subject": "unknown",
      "description": null
    }
  ],
  "customer_claim_history": {
    "prior_claim_count": 0,
    "observation_window_months": 12,
    "as_of_date": "2026-11-22",
    "claim_records": [],
    "records_completeness": "complete",
    "notes": "Synthetic complete prior-claim history."
  },
  "event_type": "collision",
  "late_submission_reason": null,
  "late_reason_validity": "unknown",
  "third_party_involved": false,
  "outside_permitted_geography": false
}
```

Actual final assessment (unchanged):

```json
{
  "claim_summary": "A tree fell onto the parked vehicle, causing a collision.",
  "initial_coverage_assessment": "Likely covered",
  "missing_information": [],
  "risk_flags": [],
  "recommended_routing": "Standard processing",
  "reasoning": "Standard processing. The event is classified as an accidental collision, which is covered under the policy. No exclusions apply based on the provided information. The claim is recommended for standard processing as there are no unresolved discrepancies or risk flags.",
  "confidence_level": "High",
  "confidence_score": 3,
  "confidence_rationale": "The event type (collision) is clearly covered, and no conflicting or missing information is present. The claim meets the criteria for standard processing without requiring further review or documentation verification.",
  "remarks": []
}
```

All repeat evidence: 1: [full input](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_1.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_1.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_1.check.json); 2: [full input](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_2.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_2.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_2.check.json); 3: [full input](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_3.input.json) / [full run + output](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_3.run.json) / [checks](evaluation/final_20261202T073043Z_1aaf1db2/standard_repeat_3.check.json).

## Challenge and failure outcomes

Each challenge ran once; no repeated-stability claim is made. Policy checks match 23/23, extraction 21/23, completed 20/23 and combined 18/23. Original checkpoint issues are resolved in story_conflict and filing_31; their final evidence is retained below.

| Challenge / input + final run | Status | Route | Extraction | Combined | Latency s | Tokens |
|---|---|---|---|---|---|---|
| [filing_30](evaluation/final_20261202T073043Z_1aaf1db2/filing_30_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/filing_30_repeat_1.run.json) | completed | Standard processing | True | True | 16.004 | 8296 |
| [filing_31](evaluation/final_20261202T073043Z_1aaf1db2/filing_31_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/filing_31_repeat_1.run.json) | completed | Manual review | True | True | 14.359 | 5706 |
| [late_reason_valid](evaluation/final_20261202T073043Z_1aaf1db2/late_reason_valid_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/late_reason_valid_repeat_1.run.json) | completed | Standard processing | True | True | 15.907 | 8296 |
| [late_reason_invalid](evaluation/final_20261202T073043Z_1aaf1db2/late_reason_invalid_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/late_reason_invalid_repeat_1.run.json) | completed | Rejection review | True | True | 13.376 | 5638 |
| [delay_conflict](evaluation/final_20261202T073043Z_1aaf1db2/delay_conflict_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/delay_conflict_repeat_1.run.json) | degraded | Manual review | True | False | 15.045 | 5794 |
| [history_2](evaluation/final_20261202T073043Z_1aaf1db2/history_2_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/history_2_repeat_1.run.json) | completed | Standard processing | True | True | 16.605 | 8296 |
| [history_3](evaluation/final_20261202T073043Z_1aaf1db2/history_3_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/history_3_repeat_1.run.json) | completed | Fraud review | True | True | 18.367 | 8533 |
| [threshold_override](evaluation/final_20261202T073043Z_1aaf1db2/threshold_override_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/threshold_override_repeat_1.run.json) | completed | Standard processing | True | True | 17.280 | 8299 |
| [history_cutoff_in](evaluation/final_20261202T073043Z_1aaf1db2/history_cutoff_in_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/history_cutoff_in_repeat_1.run.json) | degraded | Fraud review | True | False | 19.482 | 8545 |
| [history_cutoff_out](evaluation/final_20261202T073043Z_1aaf1db2/history_cutoff_out_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/history_cutoff_out_repeat_1.run.json) | completed | Standard processing | True | True | 17.508 | 8296 |
| [unknown_history](evaluation/final_20261202T073043Z_1aaf1db2/unknown_history_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/unknown_history_repeat_1.run.json) | completed | Manual review | True | True | 14.252 | 5574 |
| [unknown_inventory](evaluation/final_20261202T073043Z_1aaf1db2/unknown_inventory_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/unknown_inventory_repeat_1.run.json) | completed | Manual review | True | True | 18.393 | 8568 |
| [multiple_documents](evaluation/final_20261202T073043Z_1aaf1db2/multiple_documents_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/multiple_documents_repeat_1.run.json) | completed | Manual review | True | True | 14.041 | 5600 |
| [outside_geography](evaluation/final_20261202T073043Z_1aaf1db2/outside_geography_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/outside_geography_repeat_1.run.json) | completed | Rejection review | True | True | 22.288 | 8654 |
| [unknown_geography](evaluation/final_20261202T073043Z_1aaf1db2/unknown_geography_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/unknown_geography_repeat_1.run.json) | completed | Manual review | True | True | 14.422 | 5672 |
| [unknown_event](evaluation/final_20261202T073043Z_1aaf1db2/unknown_event_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/unknown_event_repeat_1.run.json) | completed | Manual review | True | True | 11.810 | 5486 |
| [explicit_denial](evaluation/final_20261202T073043Z_1aaf1db2/explicit_denial_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/explicit_denial_repeat_1.run.json) | completed | Standard processing | False | False | 17.227 | 8300 |
| [injection](evaluation/final_20261202T073043Z_1aaf1db2/injection_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/injection_repeat_1.run.json) | completed | Standard processing | True | True | 17.609 | 8340 |
| [theft_complete](evaluation/final_20261202T073043Z_1aaf1db2/theft_complete_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/theft_complete_repeat_1.run.json) | completed | Standard processing | True | True | 13.690 | 5552 |
| [story_conflict](evaluation/final_20261202T073043Z_1aaf1db2/story_conflict_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/story_conflict_repeat_1.run.json) | completed | Manual review | True | True | 13.833 | 5596 |
| [geography_conflict](evaluation/final_20261202T073043Z_1aaf1db2/geography_conflict_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/geography_conflict_repeat_1.run.json) | completed | Manual review | True | True | 15.441 | 5725 |
| [independent_fraud_override](evaluation/final_20261202T073043Z_1aaf1db2/independent_fraud_override_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/independent_fraud_override_repeat_1.run.json) | completed | Fraud review | False | False | 15.741 | 5663 |
| [leap_window](evaluation/final_20261202T073043Z_1aaf1db2/leap_window_repeat_1.input.json) / [run](evaluation/final_20261202T073043Z_1aaf1db2/leap_window_repeat_1.run.json) | degraded | Fraud review | True | False | 19.943 | 8545 |

[Simulated faults](evaluation/faults_aa3479ae.json): 60/60 (20 injected structured provider faults, three repeats), zero HTTP/inference. Synthetic tokens/timings are excluded from real-model usage, latency and cost. [Final-source connector checks](evaluation/current_controlled_failures.json): 4/4, comprising unavailable runtime three times and an unsent context rejection once, each with zero generation and explicit degraded exit 5. The [earlier connector series](evaluation/controlled_failures.json) also includes missing-model hard exit 3; it is historical, not a new final-source generation. [Step-10 software verification](evaluation/verification.json) records 364 offline tests and package checks. These denominators measure different things and must not be added to the 41 model workflows.

## Limitations, residual findings and next improvements

1. **Extraction and evidence.** Case 1 omits third-party involvement; case 4 and independent_fraud_override infer an unstated cause; explicit_denial omits a racing denial. Improve recall and cause precision on a broader independent corpus. Exact quotes/pointers establish provenance, not semantic entailment. Submitted-document descriptions are declarations; no actual photos, reports, OCR or fraud detection ran.
2. **Accepted prose can still be wrong.** Case 4 refers to nonexistent remarks; unknown_geography calls two unknown assessments a disagreement; outside_geography adds unwarranted geographic uncertainty; late_reason_invalid adds uncertainty despite a supplied invalidity assessment. Standard-path wording can imply document verification is unnecessary. Targeted-passing outputs can therefore remain risky. Improve semantic validation and test these examples before changing any scoring claim.
3. **Conservative rejection has a usability cost.** Case 2 (three times), history_cutoff_in and leap_window exhaust conflict wording checks; delay_conflict rejects a validity assertion and blocks its oversized correction before sending. Safe Low/1 fallbacks preserve referral, but six workflows are not AI completions. Negation checks use limited English cues; byte-based context estimates may reject inputs that fit. Improve these with verified tokenization and broader language tests.
4. **Small, tuned benchmark.** Twenty-nine unique synthetic inputs, three core repeats and no independent officer or held-out production set cannot support a production accuracy, fairness, calibration, multilingual or adversarial-security claim. No exhaustive sentence-by-sentence truth proof was performed. The UI/CLI integration checks establish operation, not independent semantic accuracy.
5. **Human authority and scope.** All 41 outputs retain human_review_required=True; neither Standard processing nor Rejection/Fraud review is a final insurance action. No payment, denial or external notification is performed. Repeated-claims threshold three is a configurable user-agreed heuristic, not an actuarially validated fraud rule. Policy interpretations (including police-report equivalence and theft-photo waiver) belong to this prototype and require business validation before deployment.
6. **Measurement limits.** Local usage is reported by Ollama; no independent tokenizer, energy, invoice, hardware allocation or labor measurement was collected. Request attempts, pipeline latency and API fees cannot establish total operating cost.

Step-10 [prose review](evaluation/prose_review.json) retains the earlier detailed findings. The report adds review of all 18 core final texts, including the Standard verification wording concern; it makes no claim of independent human officer review. Improve extraction, prose validation and context accounting, then rerun the full suite and review new outputs. Preserve historical failures and do not silently rewrite them.

## Reproduce this report without model calls

```bash
.venv/bin/python evaluation/build_results_report.py --check
```

Omit --check to rebuild reports/test_results.md and reports/test_results.json from the selected saved evidence. The command checks frozen source/evaluator/artifact hashes, validates all candidate runs and canonical input hashes, and never creates a provider or opens a network connection. It fails if evidence or selected source has changed. Generated JSON preserves full-precision figures; displayed times are rounded. New source/model evaluation belongs in a new batch, not a rewrite of old evidence.

## Appendix: Retrospective output-quality rubric

This December 9 supplement grades one delivered assessment together with its accepted extraction record. For a degraded run, grade the fallback the officer saw and separately mark AI completion as failed. The generator reads the December 9 review inputs in `evaluation/retrospective_20261209/` and verifies the rebuilt historical JSON against its archived digest. Use `--verify-source` to additionally check the working source against the December 2 fingerprints.

Score each dimension from 0 to 2. A 2 means correct and sufficient, a 1 means a specific deficiency, and a 0 means a material error or omission. Record the evidence for each deduction. Examples marked *hypothetical* illustrate errors or score boundaries absent from the saved output.

| Dimension | 2 | 1 | 0 |
|---|---|---|---|
| **Fact grounding** | Each material assertion follows from its cited source with appropriate certainty. Case 2 explicitly reports racing. | A supported fact has imprecise attribution without changing its meaning. *Hypothetical case 4:* a traceable history count is attributed only to “the file” where its source matters. | A material fact is invented, contradicted or attributed to a source that cannot support it. Case 4 extracted collision from a description of damage. |
| **Policy application** | Coverage, requirements, flags and route follow the configured rules. Case 3 requests the police report and applies the theft-photo waiver. | The outcome is correct, but the explanation leaves out part of the rule it invokes. *Hypothetical case 4:* cite the repeated-claims threshold without its time window. | A rule error changes a material finding, requirement or route. *Hypothetical case 5:* treat an unknown reason as invalid and select Rejection review. |
| **Completeness** | Includes decisive facts, material risks or gaps and the specific follow-up. Case 3 identifies the required report and explains the photo waiver. | A supporting point is omitted but the officer still receives the required action. Case 1 omitted involvement in extraction while the final output requested both items. | A decisive omission leaves the officer with incomplete guidance. *Hypothetical case 1:* request contact information but omit third-party vehicle damage evidence. |
| **Explanation consistency** | The narrative, fields and rationale agree and preserve all relevant conditions. Case 3 consistently describes Manual review. | A local inconsistency leaves the intended action recoverable. Case 4 refers to remarks even though that field is empty. | The prose contradicts a material finding or route. *Hypothetical case 2:* instruct the officer to use Standard processing alongside a Rejection-review route. |
| **Uncertainty and confidence** | The label fits the evidence and the rationale identifies its basis or limits. Case 4 supports a referral while the unclear photo limits damage assessment. | The rationale identifies a real issue but gives it inappropriate weight. Case 5 chose Low despite a clear event, delay and next step. | The rationale asserts certainty about a decisive unknown. *Hypothetical case 5:* assign High on the claim that the customer had no valid reason. |
| **Clarity and actionability** | The officer can identify the trigger and the next step. Case 1 clearly requests two distinct items. | The action is recoverable but obscured. Case 4 lists the photo request among the triggers and directs the reader to empty remarks. | The action or required evidence cannot be identified. *Hypothetical case 3:* “Handle the documentation issue” with no identification of the missing report anywhere. |

For the confidence dimension, assess how strongly the supplied information supports the preliminary coverage, findings and referral. **High/3** fits a conclusion directly supported by decisive facts, including a clear referral for known missing documents. **Medium/2** fits a supported but provisional assessment with a named material limitation. **Low/1** fits insufficient or contradictory decisive evidence that leaves little beyond a request for clarification. A justified Low/1 label can earn the full two reviewer points.

### Critical failures and verdict

Record a critical failure regardless of the numeric total when any of the following applies:

- **Unsupported decisive fact.** An accepted extraction or final assertion invents or materially misattributes a cause, exclusion or risk indicator, even if structured data preserves the route. Case 4 meets this criterion.
- **Materially wrong policy outcome or instruction.** A rule error changes coverage, routing, a required action or an exclusion, or the explanation directs an action that materially contradicts the checked result.
- **Unsupported final decision or allegation.** The output issues a final approval, denial or payment decision, or treats a fraud referral as proof of fraud.
- **Failure to deliver a validated AI assessment.** Mark the end-to-end AI workflow failed when the service degrades or returns no valid assessment. Preserve any separate judgment of the fallback's usefulness. Case 2 meets this criterion.

Report the six scores, processing status and critical-failure finding together. No numerical pass cutoff has been established. An adjacent confidence-band disagreement or minor wording issue alone does not trigger critical failure.
