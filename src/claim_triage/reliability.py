"""Checked explanation context, application-owned provenance, and conservative consistency checks.

These checks cover specified failure classes; they are not a general entailment classifier.
"""

import re

from claim_triage.facts import ClaimFacts
from claim_triage.llm_contracts import WritingDraft
from claim_triage.rules import PolicyCheckResult, RuleFinding, evaluate_claim
from claim_triage.schemas import AssessmentReference, EvidenceReference, resolve_pointer


class ConsistencyError(ValueError):
    def __init__(self, *issues):
        self.issues = tuple(dict.fromkeys(issues))
        super().__init__(",".join(self.issues))


def _conflict_assertions(text):
    """Recognize bounded English denials without masking other conflict assertions.

    This is a conservative wording guard, not narrative conflict detection or a
    general semantic classifier. Ambiguous negations remain subject to correction.
    """
    mention = r"(?:discrepanc\w*|conflict\w*|inconsisten\w*|contradict\w*)"
    modifiers = (
        r"(?:(?:known|material|apparent|identified|unresolved|information|evidence|"
        r"of|story|incident|narrative|factual|any)\s+){0,5}"
    )
    denial = re.compile(
        rf"\b(?:no|without)\s+{modifiers}{mention}\b|"
        rf"\b(?:the\s+)?absence of\s+{modifiers}{mention}\b|"
        r"\bnot\s+inconsistent\b"
    )
    positive = negative = False
    for clause in re.split(
        r"[.!?;\n]+|\b(?:but|however|yet|although|whereas|nevertheless|except)\b", text
    ):
        # Do not treat a denied/uncertain denial as an assertion of no conflict.
        ambiguous = re.search(
            r"\b(?:not|never|cannot|can't|false|incorrect|untrue|uncertain|unverified|"
            r"unconfirmed|unproven|disputed)\b",
            re.sub(r"\bnot inconsistent\b", "", clause),
        )
        matches = list(denial.finditer(clause)) if not ambiguous else []
        negative |= bool(matches)
        remaining = denial.sub("", clause) if matches else clause
        positive |= bool(re.search(rf"\b{mention}\b", remaining))
    return positive, negative


def _has_recorded_conflict(result):
    return any(
        f.state == "conflict" or "conflict" in f.code or "inconsisten" in f.code
        for f in result.risk_flags
    )


def confidence_options(facts, result):
    conflict = _has_recorded_conflict(result)
    uncertain = (
        result.initial_coverage_assessment in {"Possibly covered", "Cannot determine"}
        or conflict
        or any(f.state in {"unknown", "inadequate"} for f in result.missing_information)
        or (facts is not None and any(o.value is None for o in facts.observations))
    )
    if uncertain:
        return ("Medium", "Low")
    if result.missing_information:
        return ("High", "Medium")
    return ("High", "Medium", "Low")


def explanation_context(claim, result, facts=None):
    """Give the writer a focused view of Python-checked findings.

    Includes the claim description, coverage, route, gaps, risks, remarks, and
    applicable uncertainty, filing, geography, or history details. It avoids
    asking the model to recalculate policy from unrelated raw input.

    Returns:
        A payload with ``CLAIM_DATA`` and ``COMPUTED_POLICY_RESULT``.
    """
    # The rule engine has already assessed inventory/history. Do not ask the writer to
    # reassess unrelated absent documents, raw date intervals, or out-of-window history.
    computed = result.model_dump(
        mode="json",
        include={
            "initial_coverage_assessment",
            "recommended_routing",
            "routing_rule_id",
            "coverage_rule_ids",
            "remarks",
            "reasoning_components",
        },
    )
    for name in ("missing_information", "risk_flags"):
        computed[name] = [
            f.model_dump(include={"code", "message", "state"}) for f in getattr(result, name)
        ]
    computed["confidence_options"] = confidence_options(facts, result)
    computed["document_inventory_state"] = (
        "unknown_submission_status" if claim.documents_submitted is None else "provided_inventory"
    )
    if any("geograph" in f.code for f in result.risk_flags):
        observations = {o.name: o.value for o in facts.observations} if facts else {}
        computed["geography_assessment"] = {
            "structured_outside_permitted_geography": claim.outside_permitted_geography,
            "narrative_outside_permitted_geography": observations.get(
                "outside_permitted_geography"
            ),
            "note": "Use these supplied assessments; do not infer missing policy boundaries. "
            "When they conflict, request reconciliation of the two input sources.",
        }
    if any(f.code == "repeated_claims" for f in result.risk_flags):
        computed["history_facts"] = {
            "prior_claims_12m": result.prior_claims_12m,
            "observed_lower_bound": result.prior_claims_lower_bound,
            "trigger_threshold": result.policy.repeated_claims_threshold,
            "window_months": 12,
            "current_claim_excluded": True,
        }
    if any(
        "late" in f.code or "filing" in f.code
        for f in (*result.missing_information, *result.risk_flags)
    ):
        computed["filing_delay_days"] = result.filing_delay_days
        computed["late_reason_status"] = {
            "reason_provided": claim.late_submission_reason is not None,
            "validity": claim.late_reason_validity,
            "required_wording": "Reason not provided; validity not assessed."
            if claim.late_submission_reason is None and claim.late_reason_validity == "unknown"
            else "Use the supplied reason and validity assessment without inventing one.",
        }
    return {
        "CLAIM_DATA": {"claim_description": claim.claim_description},
        "COMPUTED_POLICY_RESULT": computed,
    }


def reference_plan(claim, facts, result):
    """Link explanation fields to original input pointers and policy rules.

    The plan supports audit and wording checks after policy evaluation. It
    does not extract facts or determine coverage; exact source links establish
    provenance, not the truth of every sentence in a model explanation.

    Returns:
        References for the summary, reasoning, and confidence rationale.
    """
    data = claim.model_dump(mode="json")

    def normalized(refs):
        by_pointer = {}
        for ref in refs:
            value = resolve_pointer(data, ref.source_pointer)
            by_pointer[ref.source_pointer] = EvidenceReference(
                source_pointer=ref.source_pointer, quote=value if isinstance(value, str) else None
            )
        return tuple(by_pointer.values())

    narrative = [EvidenceReference(source_pointer="/claim_description")]
    if facts:
        narrative.extend(facts.event_evidence)
    findings = (*result.missing_information, *result.risk_flags)
    refs = list(narrative)
    # Completeness and structured coverage need sources even when no gap is flagged.
    refs.extend(
        EvidenceReference(source_pointer="/" + name)
        for name in (
            "event_type",
            "outside_permitted_geography",
            "third_party_involved",
            "documents_submitted",
            "customer_claim_history",
            "incident_date",
            "claim_submitted_date",
        )
    )
    refs.extend(ref for finding in findings for ref in finding.evidence)
    if any("history" in f.code or f.code == "repeated_claims" for f in findings):
        refs.append(EvidenceReference(source_pointer="/claim_submitted_date"))
    if result.remarks:
        refs.append(EvidenceReference(source_pointer="/documents_submitted"))
    rules = tuple(
        dict.fromkeys(
            (
                *result.coverage_rule_ids,
                result.routing_rule_id,
                *(rule for finding in findings for rule in finding.source_rule_ids),
            )
        )
    )
    interpretations = tuple(
        dict.fromkeys(("INT-06", "INT-12", *(i for f in findings for i in f.interpretation_ids)))
    )
    return (
        AssessmentReference(
            output_pointer="/claim_summary",
            source_rule_ids=result.coverage_rule_ids or (result.routing_rule_id,),
            interpretation_ids=("INT-09",),
            evidence=normalized(narrative),
        ),
        AssessmentReference(
            output_pointer="/reasoning",
            source_rule_ids=rules,
            interpretation_ids=interpretations,
            evidence=normalized(refs),
        ),
        AssessmentReference(
            output_pointer="/confidence_rationale",
            source_rule_ids=rules,
            interpretation_ids=("INT-11",),
            evidence=normalized(refs),
        ),
    )


def _routing_and_reference_issues(all_prose, reasoning, result, allowed_ids):
    if result.recommended_routing.casefold() not in reasoning or any(
        route.casefold() in all_prose
        for route in result.policy.operational.route_precedence
        if route != result.recommended_routing
    ):
        yield "route_prose_mismatch"
    if re.search(
        r"(?:claim (?:is|has been|will be) (?:approved|rejected|paid)|"
        r"we (?:approve|reject|will pay)|proven fraud|definitely fraudulent|"
        r"automatically (?:approve|reject|pay))",
        all_prose,
    ):
        yield "final_decision_language"
    if any(
        code.upper() not in allowed_ids
        for code in re.findall(r"\b(?:cov|exc|doc|route|int)-\d+\b", all_prose)
    ):
        yield "unsupported_policy_reference"


def _document_and_geography_issues(all_prose, claim, result, codes, allowed_ids):
    narrative = (claim.claim_description or "").casefold()
    police_relevant = (
        "COV-02" in result.coverage_rule_ids
        or any("police" in code or "incident_report" in code for code in codes)
        or "police" in narrative
    )
    if "police" in all_prose and not police_relevant:
        yield "unrelated_police_report"
    if claim.documents_submitted is None and re.search(
        r"\b(?:documents? (?:are|is|were) missing|missing (?:submitted |required )?documents?|"
        r"absence of (?:submitted |required )?documents?|"
        r"no documents? (?:were |have been )?submitted)\b",
        all_prose,
    ):
        yield "unknown_inventory_asserted_missing"
    if (
        "boundar" not in narrative
        and "territor" not in narrative
        and re.search(
            r"boundar(?:y|ies)|exact permitted territory|permitted territory is not provided",
            all_prose,
        )
    ):
        yield "unsupported_geography_policy_gap"
    for expression, rule in [
        (r"driving[- ]licen[cs]e", "DOC-02"),
        (r"vehicle registration", "DOC-03"),
        (r"incident report", "DOC-05"),
        (r"claim form", "DOC-01"),
    ]:
        if (
            re.search(expression, all_prose)
            and rule not in allowed_ids
            and not re.search(expression, narrative)
        ):
            yield "unrelated_document_requirement"


def _coverage_and_waiver_issues(all_prose, result):
    if (
        "claim is not covered" in all_prose
        and result.initial_coverage_assessment == "Likely covered"
    ):
        yield "coverage_prose_mismatch"
    if "claim is covered" in all_prose and result.initial_coverage_assessment == "Not covered":
        yield "coverage_prose_mismatch"
    if (
        "COV-02" in result.coverage_rule_ids
        and result.remarks
        and re.search(
            r"provide (?:clearer )?(?:damage )?photos|photos are required|"
            r"absence of (?:damage )?photos requires",
            all_prose,
        )
    ):
        yield "waived_photo_requirement"


def _filing_and_history_issues(all_prose, reasoning_and_rationale, claim, codes):
    reason_assertions = re.sub(
        r"absence of (?:a )?valid reason (?:may|could|would|does not|cannot)\b[^.]*",
        "",
        all_prose,
    )
    if claim.late_reason_validity == "unknown" and re.search(
        r"reason (?:is|was) (?:invalid|not valid)|(?:there is|has) no valid reason|"
        r"absence of (?:a )?valid reason",
        reason_assertions,
    ):
        yield "unknown_reason_asserted_invalid"
    history_relevant = any("history" in code or code == "repeated_claims" for code in codes)
    if (
        re.search(
            r"prior claims?|previous claims?|claim history|repeated claims?",
            reasoning_and_rationale,
        )
        and not history_relevant
    ):
        yield "unrelated_history"
    if re.search(
        r"late[- ](?:submission )?reason|reason for (?:late|delay)|late submission reason",
        all_prose,
    ) and not any("late" in code or "filing" in code for code in codes):
        yield "unrelated_late_reason"


def check_writing(draft: WritingDraft, claim, facts, result, references):
    """Reject known contradictions in the model's explanation draft.

    Checks route, selected document/geography/filing/history assertions,
    references, and confidence constraints against the computed result.
    These targeted checks are not a general semantic truth test.

    Raises:
        ConsistencyError: One or more supported checks fail. Issue codes are
            retained for a bounded correction attempt.
    """
    all_prose = ". ".join(
        (draft.claim_summary, draft.reasoning, draft.confidence_rationale)
    ).casefold()
    reasoning = draft.reasoning.casefold()
    reasoning_and_rationale = reasoning + " " + draft.confidence_rationale.casefold()
    allowed_ids = {
        item for ref in references for item in (*ref.source_rule_ids, *ref.interpretation_ids)
    }
    codes = {f.code for f in (*result.missing_information, *result.risk_flags)}

    # Preserve issue order: the correction request sends these codes back to the provider.
    issues = list(_routing_and_reference_issues(all_prose, reasoning, result, allowed_ids))
    issues.extend(_document_and_geography_issues(all_prose, claim, result, codes, allowed_ids))
    issues.extend(_coverage_and_waiver_issues(all_prose, result))
    issues.extend(_filing_and_history_issues(all_prose, reasoning_and_rationale, claim, codes))

    conflict = _has_recorded_conflict(result)
    asserted_conflict, denied_conflict = _conflict_assertions(all_prose)
    if asserted_conflict and not conflict:
        issues.append("invented_conflict")
    if denied_conflict and conflict:
        issues.append("denied_checked_conflict")
    options = confidence_options(facts, result)
    if draft.confidence_level == "High" and "High" not in options:
        issues.append("unsupported_high_confidence")
    if draft.confidence_level == "Low" and "Low" not in options:
        issues.append("unsupported_document_confidence_penalty")
    if "repeated_claims" in codes and result.prior_claims_12m is not None:
        for match in re.finditer(r"\b(\d+) (?:prior |previous )?claims?\b", all_prose):
            if (
                "threshold" not in all_prose[max(0, match.start() - 35) : match.start()]
                and int(match[1]) != result.prior_claims_12m
            ):
                issues.append("history_count_mismatch")
    if issues:
        raise ConsistencyError(*issues)


def degraded_policy(claim, facts: ClaimFacts | None, registry, policy) -> PolicyCheckResult:
    result = evaluate_claim(claim, facts=facts, registry=registry, effective_policy=policy)
    data = result.model_dump()
    data["missing_information"] = result.missing_information
    data["risk_flags"] = result.risk_flags
    if facts is None and not result.matched_exclusion_ids:
        data["initial_coverage_assessment"] = "Cannot determine"
        data["coverage_rule_ids"] = ("ROUTE-02",)
    if result.recommended_routing == "Standard processing":
        data["recommended_routing"], data["routing_rule_id"] = "Manual review", "ROUTE-02"
        data["risk_flags"] = (
            *result.risk_flags,
            RuleFinding(
                code="automated_assessment_unavailable",
                message="AI assessment is unavailable; review manually.",
                state="unknown",
                source_rule_ids=("ROUTE-02",),
                interpretation_ids=("INT-09", "INT-12"),
                evidence=(EvidenceReference(source_pointer="/claim_description"),),
            ),
        )
    data["reasoning_components"] = (
        f"Initial coverage: {data['initial_coverage_assessment']}.",
        *(f.message for f in (*data["missing_information"], *data["risk_flags"])),
        f"Recommend {data['recommended_routing']}; final decisions remain with a claim officer.",
    )
    return PolicyCheckResult.model_validate(data)
