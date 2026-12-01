# Policy reference

This document is generated from the canonical [packaged registry](../src/claim_triage/resources/policy_rules.json).

The assignment rules and user-confirmed prototype interpretations are separate authorities. Rule identifiers are internal labels. This registry describes policy; claim evaluation is implemented in step 5.

Source: `2026 AI Engineer test case.pdf`, section 5.1 Policy Rules, PDF pages 5-6. Source file SHA-256: `c0d301b5cc30a8856eaea05acca9d48be5cd2853fbdff9b7888feabe372fc2a5`.

Source-policy version: `assignment-2026-v1`. Interpretation version: `1.0.0`. Schema version: `1.0.0`.

## Source policy

- **covered_events**: The policy covers accidental collision, theft, fire, flood, and third-party property damage.
- **exclusions**: The policy does not cover:
- **universal_documents**: For all claims:
- **theft_documents**: For theft:
- **third_party_documents**: For third-party damage:

| ID | Category | Original wording / source fragment | Applies to | PDF page |
|---|---|---|---|---|
| COV-01 | covered_event | accidental collision | - | 5 |
| COV-02 | covered_event | theft | - | 5 |
| COV-03 | covered_event | fire | - | 5 |
| COV-04 | covered_event | flood | - | 5 |
| COV-05 | covered_event | third-party property damage | - | 5 |
| EXC-01 | exclusion | Damage caused while driving under the influence of alcohol or drugs | - | 5 |
| EXC-02 | exclusion | Damage from illegal racing | - | 5 |
| EXC-03 | exclusion | Intentional damage | - | 5 |
| EXC-04 | exclusion | Use of vehicle outside permitted geographic coverage | - | 5 |
| EXC-05 | exclusion | Claim filed more than 30 days after the incident without valid reason | - | 5 |
| DOC-01 | document_requirement | Claim form | all_claims | 5 |
| DOC-02 | document_requirement | Copy of driving license | all_claims | 5 |
| DOC-03 | document_requirement | Vehicle registration | all_claims | 6 |
| DOC-04 | document_requirement | Photos of damage | all_claims | 6 |
| DOC-05 | document_requirement | Incident report | all_claims | 6 |
| DOC-06 | document_requirement | Police report is required | theft | 6 |
| DOC-07 | document_requirement | Third-party contact information and evidence are required | third_party_damage | 6 |
| ROUTE-01 | routing | Standard processing: clear covered event, complete documents, no risk flags | - | 6 |
| ROUTE-02 | routing | Manual review: unclear coverage, incomplete documents, or conflicting information | - | 6 |
| ROUTE-03 | routing | Fraud review: suspicious pattern, inconsistent story, repeated claims, or severe damage with weak evidence | - | 6 |
| ROUTE-04 | routing | Rejection review: clear exclusion applies | - | 6 |

The universal document context applies to DOC-01 through DOC-05. DOC-06 is theft-specific; DOC-07 is third-party-specific. Coverage fragments are members of the covered-events sentence above. Exclusion fragments inherit “The policy does not cover.”

## User-confirmed prototype interpretations

### INT-01 (DOC-05, DOC-06)

A police report satisfies both the police-report and incident-report requirements. Preserve the original document type and deduplicate requests when one police report would satisfy both.

### INT-02 (DOC-04, DOC-06)

Theft damage photos may be skipped. Add an explanatory remark when absent; do not treat absence as a blocking omission, risk flag, or confidence penalty. A police report remains required.

### INT-03 (DOC-04, DOC-07)

Third-party contact and damage evidence are separate checks. Evidence about the customer vehicle alone does not satisfy evidence about the third-party vehicle. Metadata explicitly covering both vehicles may satisfy both; unknown subject requires clarification. No special filename is required.

### INT-04 (EXC-05, ROUTE-02, ROUTE-04)

Filing more than 30 days after the incident with an unknown late reason requires manual review and a request for the reason. Missing reason does not prove invalid reason. Only explicitly established invalidity supports a clear late-filing exclusion; an officer assesses validity.

### INT-05 (ROUTE-03)

At least 3 prior submitted customer claims within a rolling 12-month window, excluding the current claim, triggers a history risk flag. Threshold is configurable. Anchor the window to the current claim submission date. Unknown history is not zero; do not annualize a 24-month count.

### INT-06 (ROUTE-01, ROUTE-02, ROUTE-03, ROUTE-04)

Apply route precedence: Rejection review for a clear exclusion; otherwise Fraud review for supported fraud indicators; otherwise Manual review for uncertainty or incompleteness; otherwise Standard processing. Retain secondary flags. Missing documents alone do not establish fraud.

### INT-07 (ROUTE-02, ROUTE-03)

Ordinary unresolved discrepancies use Manual review; a material inconsistent incident story or other supported suspicious pattern can trigger Fraud review. Severe damage with weak evidence is independent of the history threshold.

### INT-08 (EXC-04)

Permitted territory is not supplied. Do not invent geographic boundaries. Apply the exclusion only when outside-permitted-coverage status is explicitly established.

### INT-09 (ROUTE-01, ROUTE-02)

Use Cannot determine for an unknown event type. Missing or conflicting material information requires follow-up, subject to independently supported specialist routing. Coverage and routing are distinct assessments.

### INT-10 (DOC-01, DOC-02, DOC-03, DOC-04, DOC-05, DOC-06, DOC-07)

Check all applicable requirements against actual input. Submission metadata does not verify contents, authenticity, or adequacy. Explicitly unclear evidence is present but inadequate. Complete synthetic test backgrounds must preserve intentional scenario gaps and record provenance; never silently complete runtime claims.

### INT-11 (ROUTE-01, ROUTE-02, ROUTE-03, ROUTE-04)

Confidence describes AI assessment confidence: High=3, Medium=2 (normal), Low=1. Require an evidence-based rationale. Clear missing-document referrals can have high confidence. These ordinal values are not calibrated probabilities of payment, coverage, or fraud.

### INT-12 (ROUTE-01, ROUTE-02, ROUTE-03, ROUTE-04)

All outputs are preliminary support for an officer. Never automatically approve, reject, pay, settle, or send customer communications. No fraud indicator establishes proven fraud.

## Operational configuration

The data below preserves agreed defaults. `REPEATED_CLAIMS_THRESHOLD` may override the history threshold for a run; source/default data remains unchanged. The effective-policy record has its own content fingerprint.

```json
{
  "police_report_satisfies_incident_report": true,
  "theft_damage_photos_required": false,
  "theft_photo_remark": "Damage photos were not supplied; the photo requirement is skipped for this theft scenario under the agreed prototype interpretation.",
  "third_party_evidence_subject": "third_party_vehicle",
  "shared_evidence_subject": "both_vehicles",
  "late_submission_limit_days": 30,
  "unknown_late_reason_route": "Manual review",
  "repeated_claims_default_threshold": 3,
  "history_window_months": 12,
  "exclude_current_claim": true,
  "history_anchor": "claim_submitted_date",
  "route_precedence": [
    "Rejection review",
    "Fraud review",
    "Manual review",
    "Standard processing"
  ],
  "confidence_scores": {
    "High": 3,
    "Medium": 2,
    "Low": 1
  },
  "human_final_decision_required": true
}
```

## Integrity and use

- Load through `claim_triage.policy.load_policy()`, from any working directory.
- Run `claim-triage check-policy` for registry and effective-configuration diagnostics; it makes no API request.
- Use `registry.effective(repeated_claims_threshold=settings.repeated_claims_threshold)` to obtain run configuration.
- Pass the same override to `registry.grounding_context(...)` so model context includes the effective threshold rather than only its default.
- The loader rejects incomplete source inventories, duplicate IDs/keys, broken references, unrecognized fields, and invalid fixed interpretations.
- Recheck wording against the source PDF and update versions/documentation when changing registry data. Structural validation does not prove semantic equivalence to the PDF.
- Final claim decisions remain with an officer.

Registry fingerprint: `3b10ff212046b8bf2edf29c1eb4068a1288603397dd8370a37d9ec85997b742b`.
