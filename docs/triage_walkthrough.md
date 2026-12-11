# One claim through `_triage`: Case 3 theft

This is a quick lookup for the [saved 9 December v8 Case 3 input](../reports/evaluation/final_20261209T155433Z_745a472f/case_3_repeat_1.input.json) and [actual run](../reports/evaluation/final_20261209T155433Z_745a472f/case_3_repeat_1.run.json). It is a **known synthetic case**. Each JSON block below shows selected fields from that saved record; the full schemas contain additional fields. These excerpts are for reading, not for submitting as complete inputs.

```text
claim (original input)
  → first model call → facts (accepted story observations)
  → Python policy checks → result (calculated findings)
  → second model call + Python wording check → output (officer view)
```

## What the four objects look like

**`claim` — what was submitted.** The document list is declared metadata. No document file or photo was inspected.

```json
{
  "claim_id": "SYN-CASE-003",
  "claim_description": "The customer reported that the vehicle was stolen from a condominium parking area.",
  "event_type": "theft",
  "documents_submitted": [
    {"document_type": "claim_form", "status": "submitted"},
    {"document_type": "driving_license", "status": "submitted"},
    {"document_type": "vehicle_registration", "status": "submitted"},
    {"document_type": "incident_report", "status": "submitted"},
    {"document_type": "police_report", "status": "missing"}
  ],
  "customer_claim_history": {"prior_claim_count": 0, "observation_window_months": 12}
}
```

**`facts` — what the first model call said and Python accepted.** The quoted sentence supports `theft`; there were no other accepted narrative observations in this run. Structured fields in `claim` are still available separately to the rules.

```json
{
  "event_type": "theft",
  "event_evidence": [{
    "source_pointer": "/claim_description",
    "quote": "The customer reported that the vehicle was stolen from a condominium parking area."
  }],
  "observations": []
}
```

**`result` — what `evaluate_claim` calculated in Python.** Here `result` is the saved `policy_result`, before the model writes the final explanation. `ai_generated: false` describes these policy findings, not the whole assessment.

```json
{
  "initial_coverage_assessment": "Likely covered",
  "recommended_routing": "Manual review",
  "missing_information": [{
    "code": "police_report",
    "message": "Provide police report.",
    "source_rule_ids": ["DOC-06"]
  }],
  "risk_flags": [],
  "filing_delay_days": 2,
  "prior_claims_12m": 0,
  "ai_generated": false
}
```

**`output` — selected fields shown to the officer.** The saved `LLMRun.output` also contains reasoning, confidence rationale, references and other metadata. The photo remark applies the agreed theft exception; it does not mean a photo was examined.

```json
{
  "claim_summary": "The customer reported that the vehicle was stolen from a condominium parking area.",
  "initial_coverage_assessment": "Likely covered",
  "missing_information": ["Provide police report."],
  "risk_flags": [],
  "recommended_routing": "Manual review",
  "confidence_level": "Medium",
  "confidence_score": 2,
  "remarks": ["Damage photos were not supplied; the photo requirement is skipped for this theft scenario under the agreed prototype interpretation."],
  "metadata": {"processing_status": "completed", "human_review_required": true}
}
```

## What `_triage` does, in plain terms

[`_triage(claim, settings, provider, allow_degraded)`](../src/claim_triage/service.py) coordinates these steps. `settings` supplies limits and the effective history threshold; `provider` sends structured requests to the selected local model; `allow_degraded` controls whether a recoverable model error can return a visible fallback.

1. Load the policy and prepare a limited narrative view from `claim`.
2. Ask the model to interpret the story. Validate its JSON, quoted evidence and accepted `facts`.
3. Give the full structured `claim` and accepted `facts` to `evaluate_claim`. Python calculates `result` and plans source references.
4. Send those checked findings to the model for a written explanation. Check the returned wording against the findings.
5. Assemble the checked explanation, calculated fields, references and run metadata into the final `LLMRun` with `output`.
6. If a recoverable model step fails and `allow_degraded` is true, assemble an explicitly degraded fallback. Hard errors, or recoverable errors when fallback is disabled, propagate as errors.

The two model calls happen **in order**, with Python checks between them. `async` lets the function wait for model requests; it does not make the calls run in parallel. The separate evaluation runner compares saved outputs with expected answers *after* this workflow and does not supply answers to the model.
