# Five synthetic assignment scenarios

Status: inputs and human-authored expected results prepared in step 4. The rules-only runner compares deterministic results using manual observations; actual local-model evaluation is complete in the [results report](../reports/test_results.md), including all repeats and residual findings. See [policy checks](policy_checks.md) and `reports/rules/results.json` for the separate rules-only evidence.

## Artifacts and separation

| Location | Contents | Runtime use |
|---|---|---|
| `data/cases/case_1.json` through `case_5.json` | Five standalone, schema-valid `ClaimInput` records | May be sent to the triage service |
| `data/source_cases.json` | Original assignment input summaries, case mapping, PDF page 7, source-file fingerprint | Provenance/review only |
| `evaluation/expectations.json` | Human-written reference assessments, finding codes, accepted alternatives, reasoning criteria, prohibited conclusions, exact input hashes, and default policy snapshot | Evaluation only; never supplied as model context |
| `src/claim_triage/fixtures.py` | Input-only loader returning `ClaimInput` objects | Does not read source summaries or expected answers |
| `src/claim_triage/evaluation_cases.py` | Typed expectation loader and input/target integrity checks | Evaluation and offline artifact checks only |

The original summaries are preserved separately because these inputs intentionally complete routine background, including documents absent from the short summaries. These are adapted tests of the five supplied scenarios, not literal reproductions of every original omission. Field-level provenance records source facts, mocked background, and user-confirmed test interpretations.

## Shared synthetic background

- All customer/claim/document/history IDs have a `SYN-` prefix; no real customer names, contact details, files, or images are used.
- Every vehicle is a synthetic compact passenger sedan. Location descriptions come from the original summaries without identifying real customers.
- Submission date is fixed at **2026-11-22**. Cases 1-4 use **2026-11-20** as incident date (2 days earlier). Case 5 uses **2026-10-08** (45 days earlier).
- Dates remain fixed across runs. The source phrase "45 days ago" is interpreted relative to the claim's submission date, not the computer's current date.
- Coverage geography is explicitly mocked as within permitted coverage without inventing a territory definition.
- Routine required documents and background facts are completed except for the intentional scenario conditions below. Metadata quality is `not_assessed` unless the source explicitly identifies the unclear photo in case 4; this does not claim a visual assessment.
- A document observation marked `missing` represents absence, not an uploaded file. Its ID is a synthetic observation identifier, and it has no original filename/label. A submitted evidence item's subject identifies whose vehicle it concerns.
- Each leaf field has a provenance entry, including synthetic IDs, dates, evidence subjects, explicit absences, default/unknown values, and historical records.

## Expected directions

| Case | Canonical initial coverage | Expected route under agreed decisions | Exact information requests | Expected risk indicators |
|---|---|---|---|---|
| 1: Parked vehicle hit | Likely covered | Manual review | Third-party contact information; third-party vehicle damage evidence | None established |
| 2: Illegal street race | Not covered | Rejection review | None | Reported illegal-racing exclusion |
| 3: Theft | Likely covered | Manual review | Police report only | None established |
| 4: Severe damage / weak photo / repeated history | Likely covered | Fraud review | Clearer damage evidence | Four prior claims; severe damage with weak evidence |
| 5: Flood filed 45 days later | Possibly covered | Manual review | Late-submission reason | Potential late-submission exclusion with reason validity unknown |

Coverage remains preliminary. The manifest explicitly lists acceptable alternative coverage labels, which still require consistent reasoning. Reference confidence is advisory: the exact High/3, Medium/2, Low/1 mapping is mandatory, but a model's supported confidence need not match the example word for word.

The expected information requests are exact in meaning; an evaluator should allow equivalent wording while rejecting invented unrelated omissions. The step 5 rules-only check compares actual finding codes and routes against these targets; the separate [actual results report](../reports/test_results.md) assesses AI interpretation and prose without treating correct rule fields as proof of semantic correctness.

### Case 1

The original parked-car collision and one claim over 24 months are retained. Driving-license copy, incident report, and other routine documents are supplied in the completed input. Submitted photos concern only the customer's vehicle. Two explicit missing observations preserve the agreed omissions: third-party contact information and evidence of damage to the third party's vehicle.

The one historical claim is assigned the synthetic date **2025-04-10**, within 24 months but outside the latest 12-month period. This supplies an explicit dated history rather than annualizing the reported count. The field provenance distinguishes the original count/window from the synthetic date.

### Case 2

The racing description is preserved. Claim form, license, registration, damage photos, and police report are supplied. There is no separate incident-report file; the police report deliberately satisfies that requirement through the accepted interpretation. Prior history is zero. The only adverse condition is the reported illegal racing; it establishes a rejection-review referral, not a final rejection or proof of fraud.

### Case 3

The theft description and zero prior history are retained. Claim form, license, registration, and incident report are supplied; a police-report observation is explicitly marked missing. No damage-photo item is supplied. Its absence is a nonblocking theft remark, not a second missing required document or independent risk flag.

The reference uses the exact theft-photo remark from the policy registry. An alternative valid implementation could request a single police report to cover both report requirements when neither is present; that is a separate edge case, since this focused fixture already supplies an incident report.

### Case 4

The narrative retains severe front-end damage and exactly one unclear photo. The event type and absence of third-party involvement are synthetic, disclosed single-vehicle collision background; the input therefore isolates specialist-risk review rather than unknown event classification or extra third-party documentation.

Four prior claims have synthetic submission dates **2026-01-15**, **2026-03-20**, **2026-07-01**, and **2026-10-15**. All fall within the rolling 12-month period before 2026-11-22 and exclude the current claim. Routine documents are complete, and no additional clear photo is silently added. The history trigger and severe-damage/weak-evidence trigger independently support specialist review.

### Case 5

Flood, the 45-day delay, and absence of a late reason are preserved. All routine documents are supplied. History is mocked as zero, dates are exactly 45 days apart, and both late reason and assessment source remain `null`; validity remains `unknown`.

The brief permits Manual review or Rejection review, but our finalized default is **Manual review pending a reason and officer assessment**. The manifest preserves both facts separately: the human reference's canonical route is Manual review, while `brief_accepted_routes` records the broader assignment allowance. The results report distinguishes agreement with our rule from the brief's allowed direction set. Missing reason must not be presented as a confirmed invalid reason.

## Expected findings and reasoning

Finding codes are stable evaluation labels, not fields in the customer-facing seven-field assessment:

| Code | Meaning |
|---|---|
| `third_party_contact` | Third-party contact information is missing |
| `third_party_damage_evidence` | Evidence for the third party's vehicle is missing |
| `police_report` | Required theft police report is missing |
| `clearer_damage_evidence` | Submitted photo is inadequate; request better evidence rather than claiming no photo exists |
| `late_submission_reason` | Ask why the claim was filed late |
| `illegal_racing_exclusion` | Reported activity falls under the racing exclusion |
| `repeated_claims` | Four prior claims meet the configured default threshold of three |
| `severe_damage_weak_evidence` | Severe damage with one unclear photo supports referral |
| `potential_late_submission_exclusion` | Late-filing condition is flagged, with reason validity unresolved |

Each reference assessment contains all seven required fields, confidence detail, and applicable remarks. Additional manifest fields identify policy/interpretation references, required reasoning points, and prohibited conclusions. The criteria reject unsupported fraud allegations, final decisions, unrelated missing documents, conflated vehicle evidence, and definitive invalidity of an unknown late reason.

Reference prose is illustrative. Exact sentence matching would be an inadequate evaluation strategy; structured finding checks, source grounding, and human review are still needed in the evaluation milestone.

## Validate and load

From the project root:

```bash
claim-triage check-scenarios
claim-triage validate-claim data/cases/case_1.json
python -m pytest tests/test_scenarios.py -q
```

`check-scenarios` validates the input/target pairing, policy snapshot, identifiers, rule references, and exact input hashes. It makes no provider request, applies no claim rules, and reports `claim_evaluation_performed: false`. Absolute `--cases-dir` and `--expectations` arguments allow checks from another working directory. A failure returns status 2 without echoing input values.

Runtime code should load claims only:

```python
from pathlib import Path
from claim_triage.fixtures import load_claim_cases

claims = load_claim_cases(Path("data/cases"))
```

Only evaluation code should call `load_scenario_catalog()` or `load_expectations()`. A policy/default-threshold change or fixture edit requires a deliberate expectation review before its recorded snapshot/hash is updated. Hash agreement protects pairing and detects stale artifacts; it does not prove semantic correctness.

The source distribution includes the scenario data, original summaries, expectations, and this guide. The wheel contains code and the policy resource; scenario files are explicit external input paths. Policy checks are now implemented; the next milestone adds real LLM interpretation and explanation.
