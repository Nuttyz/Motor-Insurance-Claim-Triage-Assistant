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


def explanation_context(claim, result):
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
    return {
        "CLAIM_DATA": {"claim_description": claim.claim_description},
        "COMPUTED_POLICY_RESULT": computed,
    }


def reference_plan(claim, facts, result):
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


def check_writing(draft: WritingDraft, claim, facts, result, references):
    issues = []
    text = " ".join((draft.claim_summary, draft.reasoning, draft.confidence_rationale)).casefold()
    reasoning = draft.reasoning.casefold()
    if result.recommended_routing.casefold() not in reasoning or any(
        route.casefold() in text
        for route in result.policy.operational.route_precedence
        if route != result.recommended_routing
    ):
        issues.append("route_prose_mismatch")
    if re.search(
        r"(?:claim (?:is|has been|will be) (?:approved|rejected|paid)|"
        r"we (?:approve|reject|will pay)|proven fraud|definitely fraudulent|"
        r"automatically (?:approve|reject|pay))",
        text,
    ):
        issues.append("final_decision_language")
    allowed_ids = {
        item for ref in references for item in (*ref.source_rule_ids, *ref.interpretation_ids)
    }
    if any(
        code.upper() not in allowed_ids
        for code in re.findall(r"\b(?:cov|exc|doc|route|int)-\d+\b", text)
    ):
        issues.append("unsupported_policy_reference")
    codes = {f.code for f in (*result.missing_information, *result.risk_flags)}
    narrative = (claim.claim_description or "").casefold()
    police_relevant = (
        "COV-02" in result.coverage_rule_ids
        or any("police" in code or "incident_report" in code for code in codes)
        or "police" in narrative
    )
    if "police" in text and not police_relevant:
        issues.append("unrelated_police_report")
    for expression, rule in [
        (r"driving[- ]licen[cs]e", "DOC-02"),
        (r"vehicle registration", "DOC-03"),
        (r"incident report", "DOC-05"),
        (r"claim form", "DOC-01"),
    ]:
        if (
            re.search(expression, text)
            and rule not in allowed_ids
            and not re.search(expression, narrative)
        ):
            issues.append("unrelated_document_requirement")
    if "claim is not covered" in text and result.initial_coverage_assessment == "Likely covered":
        issues.append("coverage_prose_mismatch")
    if "claim is covered" in text and result.initial_coverage_assessment == "Not covered":
        issues.append("coverage_prose_mismatch")
    if (
        "COV-02" in result.coverage_rule_ids
        and result.remarks
        and re.search(
            r"provide (?:clearer )?(?:damage )?photos|photos are required|"
            r"absence of (?:damage )?photos requires",
            text,
        )
    ):
        issues.append("waived_photo_requirement")
    if claim.late_reason_validity == "unknown" and re.search(
        r"reason (?:is|was) (?:invalid|not valid)|(?:there is|has) no valid reason", text
    ):
        issues.append("unknown_reason_asserted_invalid")
    history_relevant = any("history" in code or code == "repeated_claims" for code in codes)
    if (
        re.search(
            r"prior claims?|previous claims?|claim history|repeated claims?",
            reasoning + " " + draft.confidence_rationale.casefold(),
        )
        and not history_relevant
    ):
        issues.append("unrelated_history")
    if re.search(
        r"late[- ](?:submission )?reason|reason for (?:late|delay)|late submission reason", text
    ) and not any("late" in code or "filing" in code for code in codes):
        issues.append("unrelated_late_reason")
    conflict = any(f.state == "conflict" or "inconsisten" in f.code for f in result.risk_flags)
    # Explicit absence ("no conflicting facts") is not an invented positive finding.
    conflict_text = re.sub(
        r"\b(?:no|without)\s+(?:(?:known|material|apparent|identified|unresolved|"
        r"information|evidence|of)\s+){0,3}"
        r"(?:discrepanc\w*|conflict\w*|inconsisten\w*)\b|\bnot\s+inconsistent\b",
        "",
        text,
    )
    if re.search(r"discrepanc|conflict|inconsisten", conflict_text) and not conflict:
        issues.append("invented_conflict")
    uncertain = (
        result.initial_coverage_assessment in {"Possibly covered", "Cannot determine"}
        or conflict
        or any(f.state in {"unknown", "inadequate"} for f in result.missing_information)
        or (facts is not None and any(o.value is None for o in facts.observations))
    )
    if draft.confidence_level == "High" and uncertain:
        issues.append("unsupported_high_confidence")
    if draft.confidence_level == "Low" and result.missing_information and not uncertain:
        issues.append("unsupported_document_confidence_penalty")
    if "repeated_claims" in codes and result.prior_claims_12m is not None:
        for match in re.finditer(r"\b(\d+) (?:prior |previous )?claims?\b", text):
            if (
                "threshold" not in text[max(0, match.start() - 35) : match.start()]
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
