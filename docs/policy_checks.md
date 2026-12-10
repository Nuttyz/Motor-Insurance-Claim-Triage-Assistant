# Deterministic policy checks and routing

Step 5 implements the source policy plus the finalized prototype interpretations. Entry point: `claim_triage.rules.evaluate_claim()`. Results are `PolicyCheckResult` records explicitly marked `ai_generated: false`; they are not completed seven-field LLM assessments or final claim decisions.

## Run and reproduce

```bash
claim-triage check-rules data/cases/case_2.json --facts data/rule_facts/case_2.json
python evaluation/check_rules.py
python -m pytest tests/test_rules.py -q
```

The second command writes actual deterministic results and input/code fingerprints to `reports/rules/results.json`. Its five input/target comparisons cover route, allowed coverage, exact information-request codes, risk codes, and remarks. It uses the default policy profile and explicitly manual observations, makes zero API requests, and is not a measurement of AI interpretation or explanation quality.

`REPEATED_CLAIMS_THRESHOLD` applies to the single-case CLI. The reproducible scenario script deliberately uses the reviewed default profile of 3; it does not silently apply a changed environment cutoff to unchanged expected results.

## Interpretation boundary

The policy engine does not classify free text with keywords. `ClaimFacts` contains only evidence-linked observations and optional interpreted event type. An observation has a named indicator, `true`/`false`/`null` value, and one or more references into the claim. `null` means the cited indicator remains uncertain; omitted observations mean no such assertion is being made, not a verified negative.

Names cover intoxicated driving, illegal racing, intentional damage, outside-permitted geography, third-party involvement, severe damage, suspicious patterns, material story inconsistencies, and ordinary conflicting information. Observations have unique names; extracted event types require citations. Quotes/spans must exist exactly in the cited claim fields and cannot cite provenance notes. Duplicate observations, absent evidence, wrong claim IDs, and fabricated references fail validation.

The five files in `data/rule_facts/` are **manual test observations**, not AI outputs. Case 2 cites the reported illegal race, case 4 cites severe damage, and cases 1/3/5 have no additional adverse narrative observations. Structured event, history, dates, and document metadata remain in the existing claim inputs. The engine never loads expected assessments or looks up decisions by case ID.

When `facts=None`, narrative review is unavailable and Standard processing is blocked by an explicit information request. Independently supported structured exclusions or history risks can still support specialist referral. A caller supplying a `ClaimFacts` record asserts that interpretation has occurred; the later application must obtain it from the real model workflow. Matching a quote verifies its existence, not semantic entailment or incident truth. This boundary is exercised with both positive and negative observations; merely mentioning "illegal race" does not automatically establish an exclusion.

## Document checks

- Check all universal requirements against the provided inventory. `null` inventory creates confirmation requests with unknown status; an explicit empty inventory establishes absence.
- Accept a police report for an incident-report requirement. For theft without either report, request the police report once, since it can satisfy both requirements.
- Skip theft damage-photo requirements. If no photos were submitted, return the registry's explanatory remark; photo absence creates no independent risk or confidence penalty. The rule engine does not assign AI confidence.
- Evaluate third-party contact and damage evidence separately. Customer-only photos do not satisfy third-party evidence. Explicit shared evidence can satisfy both vehicle checks.
- For a first-party event, the primary photo subject is the customer vehicle; for a third-party property-damage event, it is the third party. A suitable third-party photo can satisfy both universal damage-photo and conditional evidence requirements without inventing customer damage or requesting duplicate evidence.
- Submitted-but-unclear evidence gets an improvement request. Unknown vehicle subject gets clarification rather than an assertion that evidence is absent. Multiple clear/unclear files of a type are considered together; usable evidence can satisfy the requirement.
- Missing photos alone do not prove fraud. A positive severe-damage observation plus known weak/missing damage evidence can trigger fraud review. Unknown photo submission does not establish known weakness. Adequate alternative damage evidence prevents referral solely from photo absence, while the required photo still remains an information request.

These are checks on supplied metadata, not image inspection, authenticity verification, or document-content analysis.

## Filing delay and reason validity

Use calendar-day subtraction when both dates exist. Preserve separately reported delay and flag a discrepancy rather than choosing a convenient value. `filing_delay_days` is null when conflicting values leave the delay unresolved. Missing dates remain explicit information requests; a reported delay can still flag a possible issue.

- Exactly 30 days does not trigger the exclusion.
- More than 30 days with no reason: request the reason, flag the potential exclusion, and use Manual review unless an independent higher-priority trigger applies.
- Reason supplied but validity unknown: request an officer's assessment.
- Explicitly invalid reason/absence of a valid reason, with a supplied assessment source and unconflicted timing: apply the late-filing exclusion for Rejection review.
- Valid reason established by an explicit assessment: no late-filing exclusion. If its actual text is absent, request it for the record.

The engine does not invent criteria for a reason's validity. Unknown reason is not converted into an invalid reason. Clear unrelated exclusions retain their routing priority even when filing data also needs follow-up.

## History and configurable threshold

Anchor the rolling 12-calendar-month period to the current claim's submission date, never the execution clock. The lower calendar-month boundary is inclusive; date-only records on the submission date are eligible except for the current claim ID, which is always excluded. Clamp a leap-day lookback to the last valid day in the prior-year month. Ignore records outside the window, including later records.

An exact count comes from either:

1. An explicitly prior-claims aggregate for exactly 12 months, aligned to the current submission date; or
2. A complete, dated record inventory with an aligned anchor and a scope covering at least those 12 months.

Do not annualize longer-window aggregates, assume an absent/stale observation period, or treat unknown history as zero. Complete records can establish the recent count from a 24-month inventory without annualization. Summary/record contradictions create a history clarification and ordinary conflict flag, not an automatic fraud allegation.

A partial inventory with at least three established in-window prior claims can support a referral even when the exact total is unknown. The result separates `prior_claims_12m` (exact or null) from `prior_claims_lower_bound` (observed dated records). Unknown exact totals retain an information request, while an independently established lower bound may still trigger specialist review.

Default comparison: `known_count_or_lower_bound >= 3`. Apply the configured positive-integer override through an effective-policy snapshot. Counts 2/3/4, an override to 4/5, current-claim exclusion, window boundaries, leap days, partial data, and contradictions are tested.

## Exclusions, coverage, and routing

Apply reported intoxicated driving, illegal racing, intentional damage, or outside-permitted geography only when supported by an established input/observation. A contradiction between structured and interpreted values requires clarification; it does not silently resolve in favor of exclusion. No geographic territory is invented.

Routing uses the registry's accepted precedence:

1. **Rejection review:** a clear exclusion applies.
2. **Fraud review:** supported repeated history, suspicious pattern, or severe damage with weak evidence. Automated inconsistent-story detection is deferred.
3. **Manual review:** missing information, unresolved policy applicability, ordinary discrepancies, or incomplete narrative interpretation.
4. **Standard processing:** clear covered event, complete applicable information/documents, no established flags, and narrative review available.

Retain secondary risk flags and information requests when a higher-priority route wins. Concrete input discrepancies retain Manual review. Narrative conflicting-information and inconsistent-story labels are deferred and cannot trigger routing, including when legacy fact records contain them.

Coverage is separate: a clear exclusion -> Not covered; unknown/conflicting event -> Cannot determine; known covered event with a potential unresolved exclusion -> Possibly covered; otherwise known covered event -> Likely covered. Document gaps can change routing without implying noncoverage.

## Result and validation limits

The result records effective policy/version/fingerprint, preliminary coverage, route and route-rule ID, applicable coverage/exclusion IDs, finding codes/messages/states, policy/interpretation references, input evidence, remarks, timing/history values, and concise explanation components. Source references are checked against the registry and input. Review routes never automatically approve, reject, pay, or contact a customer.

This layer does not produce model confidence, a claim summary, or an AI-generated explanation. Those remain in the LLM workflow. `check-rules` may be used without API credentials, and source/wheel packaging checks verify that the engine works independently of evaluation answers.

Next: replace manual interpretation in the full workflow with real structured model observations, while continuing to use this deterministic policy boundary and its tests.
