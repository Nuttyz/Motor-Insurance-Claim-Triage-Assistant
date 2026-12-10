# Input and output data contracts

Contract version: **1.0.0**. Canonical implementation: `src/claim_triage/schemas.py`.

These are application data contracts, not claim-decision logic. They validate shape, basic consistency, provenance references, and audit identity. Applying policy, counting history, and selecting routes are implemented separately in the step 5 engine; verifying interpretation entailment and full model-response consistency remain later workflow responsibilities.

## Use and exports

```bash
claim-triage show-schema input
claim-triage show-schema assessment
claim-triage show-schema output
claim-triage validate-claim path/to/claim.json
```

All four operations are offline and do not load API configuration or make provider requests. `validate-claim` returns status 0 for a structurally valid claim and 2 for malformed/unreadable/oversized input. Validation diagnostics omit field values and raw exception context. Claim JSON is limited to 1 MiB; individual text fields and inventories also have declared limits.

Published JSON Schema files:

- [Input](schemas/input.schema.json): canonical normalized `ClaimInput`.
- [Assessment](schemas/assessment.schema.json): seven-field assessment plus confidence detail and remarks.
- [Complete output](schemas/output.schema.json): assessment plus application-owned audit metadata.

The files are generated from Pydantic models and checked for drift by tests. Run `show-schema` again to regenerate one after a deliberate contract change. They use JSON Schema Draft 2020-12. Cross-field validators and claim/registry reference checks must also run in Python; JSON Schema alone does not express all invariants. These are application schemas; provider-specific schema compatibility will be handled in the LLM integration milestone.

## Input: `ClaimInput`

Only a nonblank `claim_id` is required to preserve the distinction between a malformed input and an incomplete claim. A sparse claim is valid input for uncertainty handling; it is not a complete claim or a recommendation to process it normally. Empty strings are rejected for supplied text fields; use `null` for an unknown value. Unknown fields are rejected rather than silently ignored.

| Field | Meaning |
|---|---|
| `schema_version` | Fixed `1.0.0` |
| `claim_id` | Nonblank identifier, up to 128 characters |
| `customer_id` | Synthetic/anonymized identifier; nullable |
| `vehicle` | Vehicle description/category; nullable |
| `incident_date` | ISO `YYYY-MM-DD` date; nullable |
| `claim_submitted_date` | ISO date; nullable; cannot precede a known incident date |
| `claim_description` | Original free text, including whitespace/Unicode; nullable |
| `documents_submitted` | Document observations; `null` means unknown inventory, `[]` means explicitly empty |
| `customer_claim_history` | Scoped aggregate and/or raw history records; nullable |
| `event_type` | `collision`, `theft`, `fire`, `flood`, `third_party_property_damage`, `other`, or `null` |
| `reported_submission_delay_days` | Nonnegative integer asserted in input; nullable; not silently substituted for calculated delay |
| `late_submission_reason` | Supplied reason; nullable |
| `late_reason_validity` | `unknown`, `valid`, or `invalid`; default `unknown` |
| `late_reason_assessment_source` | Explicit source/assessor for known validity; required when validity is not unknown |
| `third_party_involved` | Strict boolean or `null` |
| `outside_permitted_geography` | Strict boolean or `null`; no territory is invented |
| `provenance` | Field-level origins and source references; empty by default |

Dates reject timestamps, numeric epochs, invalid calendar dates, and shorthand date strings. Dates are never filled from the execution clock. A reported delay conflicting with date arithmetic is retained for the later rule engine to flag, not silently repaired here.

No API keys, expected routes, evaluation judgments, or arbitrary final-decision fields belong in this contract. Store original assignment summaries and expected results outside the runtime claim input in the fixture/evaluation layer.

## Documents and evidence

Each `DocumentEvidence` has a unique `document_id`, canonical `document_type`, optional original label/description, status, quality, and subject.

- Types: `claim_form`, `driving_license`, `vehicle_registration`, `damage_photos`, `incident_report`, `police_report`, `third_party_contact`, `damage_evidence`, and `other`.
- Status: `submitted` (default), `missing`, or `unknown`.
- Quality: `not_assessed` (default), `adequate`, or `unclear`. An unsubmitted/unknown document cannot have an assessed quality.
- Subject: `customer_vehicle`, `third_party_vehicle`, `both_vehicles`, or `unknown` (default).

Customer photos and third-party damage evidence remain distinguishable. Shared evidence can have subject `both_vehicles`. Metadata is not visual inspection or authenticity verification. Multiple files may share a type but must have distinct IDs.

A small explicit alias map accepts common labels such as `Driver's License`, `Copy of driving license`, `Photos of damage`, and `Police report`, preserving the supplied spelling in `original_label`. Canonical exported data uses the enum names. Unknown labels are rejected as types; callers can use `document_type: other` and preserve the unknown text in `original_label`. Filenames are not interpreted as document contents.

Police reports retain their own type. Satisfying the incident-report requirement with a police report is a separate policy interpretation, applied in step 5. Likewise, the theft-photo exception becomes a remark instead of a missing required item in the rule engine; the input still accurately records what was submitted.

## Claim history

`ClaimHistory` distinguishes an absent history, a known zero count, an unknown count, and an available record inventory:

- `prior_claim_count`: nullable nonnegative integer, explicitly excluding the current claim.
- `observation_window_months`: nullable positive integer. A count without a window remains unscoped.
- `as_of_date`: nullable calendar date establishing the aggregate's historical anchor.
- `claim_records`: nullable list of unique claim IDs and optional submission dates.
- `records_completeness`: `complete`, `partial`, or `unknown` (default); a completeness assertion requires a record inventory.
- `notes`: optional source information.

Raw records may include the current claim; the history calculator excludes it by ID before counting. Summary counts already mean prior claims. Partial inventories are not silently treated as complete. Aggregate/record discrepancies are preserved for review rather than resolved through an invented count.

The accepted trigger remains 3 prior claims within a rolling 12-month period, anchored to the current submission date, with the threshold configurable. This schema does not calculate the window, annualize a 24-month count, or infer unknown history as zero. Counts reject booleans, numeric strings, fractional values, and negatives.

## Provenance and references

`FieldProvenance` records a JSON Pointer into claim data, an origin (`source_provided`, `mocked_background`, `user_confirmed_test_interpretation`, or `user_provided`), and optional source reference/note. Pointers must resolve; provenance cannot cite itself. An intentionally missing field can be referenced with its value still `null`.

`EvidenceReference` points into the normalized claim JSON. An optional quote must occur in that field. If offsets are supplied, both start and end are required along with the quote. Offsets are **zero-based Python Unicode character indices, start-inclusive/end-exclusive**, not byte offsets. The exact slice must match, and offsets cannot exceed the text length. Original narratives and document labels are not trimmed, so reference positions remain stable.

An `AssessmentReference` connects a particular output field/item to source rule IDs, interpretation IDs, and evidence references. After constructing an output, call:

```python
validate_output_context(claim, output, registry)
```

This checks claim identity, the effective policy snapshot, allowed rule/interpretation IDs, resolvable input/output pointers, and exact quotes/spans. Reference existence is a mechanical check; it does not establish factual truth or semantic support. Coverage/routing consistency and required citation coverage are checked later by the rule/service layer.

For a configured threshold override, pass the application's actual `effective_policy=registry.effective(repeated_claims_threshold=settings.repeated_claims_threshold)` as well. Without that argument, validation expects the registry default. The expected cutoff is never inferred from the output's self-reported metadata.

## Assessment and final output

`TriageAssessment` contains the following required fields, in assignment order:

| Field | Allowed values / type |
|---|---|
| `claim_summary` | Nonblank short text |
| `initial_coverage_assessment` | `Likely covered`, `Possibly covered`, `Not covered`, `Cannot determine` |
| `missing_information` | Explicit list, including an empty list where appropriate |
| `risk_flags` | Explicit list, including an empty list where appropriate |
| `recommended_routing` | `Standard processing`, `Manual review`, `Fraud review`, `Rejection review` |
| `reasoning` | Nonblank explanation |
| `confidence_level` | `High`, `Medium`, or `Low` |

Additional fields are `confidence_score`, `confidence_rationale`, and an optional `remarks` list. The label/score pairing is enforced: High/3, Medium/2, Low/1. The business wording "normal" corresponds to Medium, but `Normal` is not an allowed output enum. Scores are ordinal assessment confidence, not probabilities. Missing required evidence can support a high-confidence referral; there is no automatic completeness-based confidence downgrade.

`render_required_fields()` renders the seven exact headings in order. UI display of score, confidence rationale, references, and remarks will accompany those fields in its milestone. A final approval/rejection field is not accepted. Textual overstatement cannot be ruled out by a schema and requires the later policy/semantic checks.

`TriageOutput` extends the assessment with `RunMetadata`. The LLM should generate the assessment portion; the application owns audit metadata and must not ask the model to invent timing, token usage, or policy fingerprints.

Audit metadata includes claim/run IDs; timezone-aware generation time; full effective policy snapshot and matching fingerprint; contract version; provider/model/prompt identity; actual provider request count; optional latency/usage; optional observed prior-claim count; references; fallback/replay origin; and an always-true human-review requirement.

| Status | Mode | Required conditions |
|---|---|---|
| `completed` | `live_llm` | Provider, model, prompt version, and at least one recorded provider request |
| `degraded` | `deterministic_fallback` | Explicit fallback reason; final confidence Low/1 |
| `replay` | `saved_output_replay` | Original run identifier, visibly separate from a newly completed live result |

Unknown token counts/latency remain `null`; zero means an observed zero. Counts are nonnegative integers, and a supplied total must equal supplied input plus output tokens. Latency must be finite and nonnegative. The run's effective threshold and registry versions are retained in the policy snapshot; changing a threshold changes its effective fingerprint.

Schema-valid audit fields are assertions, not proof a provider request occurred. The implemented service populates them from actual runtime events. The contract can represent a labeled replay, but the CLI/UI expose no replay mode and never present saved output as new inference. Unit tests use explicitly synthetic objects, not fabricated live-evaluation results.

## Validation boundaries

All contract models forbid unknown fields and use immutable records/tuples. Standard Pydantic validation must be used for untrusted data; bypass constructors such as `model_construct()` or unvalidated copies are not ingestion paths. The CLI omits raw values from errors; callers should likewise avoid logging raw `ValidationError.errors()` inputs.

The implementation uses Pydantic [field/model validators](https://docs.pydantic.dev/latest/concepts/validators/) for cross-field checks and its [JSON Schema generation](https://docs.pydantic.dev/latest/concepts/json_schema/) for machine-readable artifacts. No provider SDK call, policy decision, actual claim evaluation, or test-case benchmark is part of this milestone.
