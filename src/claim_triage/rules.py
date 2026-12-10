"""Deterministic policy checks. No LLM calls, text classification, or final decisions."""

from calendar import monthrange
from datetime import date
from typing import Literal

from claim_triage.facts import DEFERRED_NARRATIVE_OBSERVATIONS, ClaimFacts, validate_facts
from claim_triage.policy import EffectivePolicy, PolicyRegistry, Route, load_policy
from claim_triage.schemas import (
    ClaimInput,
    Contract,
    Count,
    Coverage,
    EvidenceReference,
    Identifier,
    ShortText,
    resolve_pointer,
)


class RuleFinding(Contract):
    code: Identifier
    message: ShortText
    state: Literal["missing", "unknown", "inadequate", "flag", "conflict"]
    source_rule_ids: tuple[Identifier, ...]
    interpretation_ids: tuple[Identifier, ...]
    evidence: tuple[EvidenceReference, ...]


class PolicyCheckResult(Contract):
    claim_id: Identifier
    policy: EffectivePolicy
    effective_policy_fingerprint: str
    narrative_interpretation: Literal["manual_test", "llm", "unavailable"]
    initial_coverage_assessment: Coverage
    recommended_routing: Route
    routing_rule_id: Identifier
    coverage_rule_ids: tuple[Identifier, ...]
    missing_information: tuple[RuleFinding, ...]
    risk_flags: tuple[RuleFinding, ...]
    matched_exclusion_ids: tuple[Identifier, ...]
    remarks: tuple[ShortText, ...]
    filing_delay_days: Count | None
    prior_claims_12m: Count | None
    prior_claims_lower_bound: Count
    reasoning_components: tuple[ShortText, ...]
    human_review_required: Literal[True] = True
    ai_generated: Literal[False] = False


def _ref(pointer):
    return EvidenceReference(source_pointer=pointer)


class _Findings:
    def __init__(self):
        self.missing = {}
        self.risks = {}
        self.fraud_codes = set()
        self.exclusions = set()
        self.potential_exclusion = False
        self.remarks = []

    def add(self, target, code, message, rules, refs, *, state, interpretations=()):
        target.setdefault(
            code,
            RuleFinding(
                code=code,
                message=message,
                state=state,
                source_rule_ids=rules,
                interpretation_ids=interpretations,
                evidence=refs,
            ),
        )

    def need(self, code, message, rules, refs, *, state="unknown", interpretations=()):
        self.add(
            self.missing, code, message, rules, refs, state=state, interpretations=interpretations
        )

    def risk(self, code, message, rules, refs, *, fraud=False, state="flag", interpretations=()):
        self.add(
            self.risks, code, message, rules, refs, state=state, interpretations=interpretations
        )
        if fraud:
            self.fraud_codes.add(code)

    def reconcile_observation(self, observations, name, structured=None):
        """Return the effective value and record any conflict or need for clarification."""
        observation = observations.get(name)
        if observation is None:
            return structured
        if structured is not None and observation.value != structured:
            refs = observation.evidence + (_ref("/" + name),)
            self.risk(
                "conflicting_" + name,
                f"Structured and interpreted {name.replace('_', ' ')} conflict.",
                ("ROUTE-02",),
                refs,
                state="conflict",
                interpretations=("INT-07",),
            )
            self.need(
                "clarify_" + name,
                f"Clarify {name.replace('_', ' ')}.",
                ("ROUTE-02",),
                refs,
            )
            return None
        if observation.value is None:
            self.need(
                "clarify_" + name,
                f"Clarify {name.replace('_', ' ')}.",
                ("ROUTE-02",),
                observation.evidence,
            )
        return observation.value


def _subtract_months(anchor: date, months: int) -> date:
    index = anchor.year * 12 + anchor.month - 1 - months
    year, month = divmod(index, 12)
    # A lower bound before the representable calendar includes all representable dates.
    if year < 1:
        return date.min
    month += 1
    return date(year, month, min(anchor.day, monthrange(year, month)[1]))


def _history(claim, checks, months):
    history, anchor = claim.customer_claim_history, claim.claim_submitted_date
    refs = (_ref("/customer_claim_history"), _ref("/claim_submitted_date"))
    rules, ints = ("ROUTE-03",), ("INT-05",)
    if history is None:
        checks.need(
            "claim_history",
            "Provide claim history for the twelve months before submission.",
            rules,
            refs,
            interpretations=ints,
        )
        return None, 0
    if anchor is None:
        # The date request is already emitted by filing checks; do not invent absent history.
        return None, 0
    lower = _subtract_months(anchor, months)
    records = [r for r in history.claim_records or () if r.claim_id != claim.claim_id]
    dated = [r for r in records if r.submitted_date is not None]
    observed = sum(lower <= r.submitted_date <= anchor for r in dated)
    aligned = history.as_of_date == anchor
    records_complete = (
        history.claim_records is not None
        and history.records_completeness == "complete"
        and len(dated) == len(records)
        and aligned
        and history.observation_window_months is not None
        and history.observation_window_months >= months
    )
    summary_exact = (
        history.prior_claim_count is not None
        and aligned
        and history.observation_window_months == months
    )
    conflict = summary_exact and observed > history.prior_claim_count
    if records_complete and history.prior_claim_count is not None:
        scope_start = _subtract_months(anchor, history.observation_window_months)
        scope_count = sum(scope_start <= r.submitted_date <= anchor for r in dated)
        conflict = conflict or scope_count != history.prior_claim_count
    if conflict:
        checks.risk(
            "conflicting_claim_history",
            "History counts conflict with supplied records.",
            rules,
            refs,
            state="conflict",
            interpretations=ints,
        )
        checks.need(
            "clarify_claim_history",
            "Clarify the conflicting claim-history data.",
            rules,
            refs,
            interpretations=ints,
        )
        return None, 0
    exact = observed if records_complete else history.prior_claim_count if summary_exact else None
    if exact is None:
        checks.need(
            "claim_history",
            "Confirm complete, submission-anchored twelve-month history.",
            rules,
            refs,
            interpretations=ints,
        )
    return exact, observed


def _documents(claim, event, third_party, policy, checks):
    documents = claim.documents_submitted
    rows = list(enumerate(documents or ()))
    inventory_ref = (_ref("/documents_submitted"),)

    def require(code, label, kinds, rule, *, subject=None):
        rule_ids = (
            (rule, "DOC-07")
            if event == "third_party_property_damage" and code == "damage_photos"
            else (rule,)
        )
        candidates = [(i, d) for i, d in rows if d.document_type in kinds]
        submitted = [(i, d) for i, d in candidates if d.status == "submitted"]
        relevant = [
            (i, d)
            for i, d in submitted
            if subject is None or d.subject in (subject, "both_vehicles")
        ]
        good = [(i, d) for i, d in relevant if d.quality != "unclear"]
        if good:
            return True, False
        unknown_subject = [(i, d) for i, d in submitted if subject and d.subject == "unknown"]
        unknown = documents is None or any(d.status == "unknown" for _, d in candidates)
        unclear = bool(relevant)
        if unknown_subject and not relevant:
            checks.need(
                code + "_subject",
                f"Clarify which vehicle the {label.lower()} concerns.",
                rule_ids,
                tuple(_ref(f"/documents_submitted/{i}") for i, _ in unknown_subject),
                interpretations=("INT-03", "INT-10"),
            )
            return False, False
        if unclear:
            request_code = (
                "clearer_third_party_damage_evidence"
                if code == "third_party_damage_evidence"
                else "clearer_damage_evidence"
                if subject
                else "clearer_" + code
            )
            checks.need(
                request_code,
                f"Provide clearer {label.lower()}.",
                rule_ids,
                tuple(_ref(f"/documents_submitted/{i}") for i, _ in relevant),
                state="inadequate",
                interpretations=("INT-10",),
            )
        else:
            checks.need(
                code,
                ("Confirm submission of " if unknown else "Provide ") + label.lower() + ".",
                rule_ids,
                inventory_ref,
                state="unknown" if unknown else "missing",
                interpretations=("INT-10",),
            )
        return False, unclear or (documents is not None and not unknown)

    require("claim_form", "Claim form", {"claim_form"}, "DOC-01")
    require("driving_license", "Driving-license copy", {"driving_license"}, "DOC-02")
    require("vehicle_registration", "Vehicle registration", {"vehicle_registration"}, "DOC-03")
    weak_damage = False
    if event == "theft" and not policy.theft_damage_photos_required:
        if not any(d.document_type == "damage_photos" and d.status == "submitted" for _, d in rows):
            checks.remarks.append(policy.theft_photo_remark)
    else:
        subject = (
            "third_party_vehicle" if event == "third_party_property_damage" else "customer_vehicle"
        )
        _, weak_damage = require(
            "damage_photos", "Damage photos", {"damage_photos"}, "DOC-04", subject=subject
        )
    if event == "theft":
        # Requesting the police report once also resolves incident-report absence.
        require("police_report", "Police report", {"police_report"}, "DOC-06")
    else:
        kinds = {"incident_report"}
        if policy.police_report_satisfies_incident_report:
            kinds.add("police_report")
        require("incident_report", "Incident report", kinds, "DOC-05")
    if third_party is True:
        require(
            "third_party_contact",
            "Third-party contact information",
            {"third_party_contact"},
            "DOC-07",
        )
        if event != "third_party_property_damage":
            require(
                "third_party_damage_evidence",
                "Third-party vehicle damage evidence",
                {"damage_evidence", "damage_photos"},
                "DOC-07",
                subject="third_party_vehicle",
            )
    damage_subject = (
        "third_party_vehicle" if event == "third_party_property_damage" else "customer_vehicle"
    )
    if any(
        d.document_type == "damage_evidence"
        and d.status == "submitted"
        and d.subject in (damage_subject, "both_vehicles")
        and d.quality != "unclear"
        for _, d in rows
    ):
        # Missing required photos alone do not make otherwise supported severe damage suspicious.
        weak_damage = False
    return weak_damage


def _filing(claim, checks, limit):
    refs = tuple(
        _ref(p)
        for p in ["/incident_date", "/claim_submitted_date", "/reported_submission_delay_days"]
    )
    for field, label in [
        ("incident_date", "Incident date"),
        ("claim_submitted_date", "Claim submission date"),
    ]:
        if getattr(claim, field) is None:
            checks.need(field, f"Provide the {label.lower()}.", ("EXC-05",), (_ref("/" + field),))
    computed = (
        (claim.claim_submitted_date - claim.incident_date).days
        if claim.incident_date is not None and claim.claim_submitted_date is not None
        else None
    )
    reported = claim.reported_submission_delay_days
    conflict = computed is not None and reported is not None and computed != reported
    if conflict:
        checks.risk(
            "conflicting_submission_delay",
            "Reported filing delay conflicts with the supplied dates.",
            ("EXC-05",),
            refs,
            state="conflict",
            interpretations=("INT-04",),
        )
        checks.need(
            "clarify_submission_delay",
            "Clarify incident/submission dates and the reported delay.",
            ("EXC-05",),
            refs,
            interpretations=("INT-04",),
        )
    delay = None if conflict else computed if computed is not None else reported
    possibly_late = any(d is not None and d > limit for d in (computed, reported))
    if not possibly_late:
        return delay
    reason_refs = refs + tuple(
        _ref(p)
        for p in [
            "/late_submission_reason",
            "/late_reason_validity",
            "/late_reason_assessment_source",
        ]
    )
    if not conflict and claim.late_reason_validity == "invalid":
        checks.exclusions.add("EXC-05")
        checks.risk(
            "late_submission_exclusion",
            "Filing exceeds 30 days and an explicit assessment establishes no valid reason.",
            ("EXC-05",),
            reason_refs,
            interpretations=("INT-04",),
        )
        return delay
    if claim.late_submission_reason is None:
        checks.need(
            "late_submission_reason",
            "Request the late-submission reason.",
            ("EXC-05",),
            reason_refs,
            state="missing",
            interpretations=("INT-04",),
        )
    elif claim.late_reason_validity == "unknown":
        checks.need(
            "late_reason_validity",
            "Obtain an officer's assessment of the late reason's validity.",
            ("EXC-05",),
            reason_refs,
            interpretations=("INT-04",),
        )
    if conflict or claim.late_reason_validity != "valid":
        checks.potential_exclusion = True
        checks.risk(
            "potential_late_submission_exclusion",
            "Potential late-filing exclusion; timing or reason validity remains unresolved.",
            ("EXC-05",),
            reason_refs,
            interpretations=("INT-04",),
        )
    return delay


def _resolve_third_party(claim, event, observations, checks):
    third_party = checks.reconcile_observation(
        observations, "third_party_involved", claim.third_party_involved
    )
    if event == "third_party_property_damage":
        if third_party is False:
            checks.need(
                "clarify_third_party_involved",
                "Clarify conflicting third-party involvement.",
                ("DOC-07", "ROUTE-02"),
                (_ref("/third_party_involved"), _ref("/event_type")),
            )
        third_party = True
    elif third_party is None:
        checks.need(
            "third_party_involvement",
            "Confirm whether third-party damage requirements apply.",
            ("DOC-07",),
            (_ref("/third_party_involved"),),
            interpretations=("INT-03",),
        )
    return third_party


def _record_exclusions(claim, observations, checks):
    geo = checks.reconcile_observation(
        observations, "outside_permitted_geography", claim.outside_permitted_geography
    )
    if geo is None and "outside_permitted_geography" not in observations:
        checks.need(
            "geographic_scope",
            "Confirm whether the incident was within permitted geography.",
            ("EXC-04",),
            (_ref("/outside_permitted_geography"),),
            state="unknown",
            interpretations=("INT-08",),
        )
        checks.potential_exclusion = True
        checks.risk(
            "potential_geographic_exclusion",
            "Geographic coverage remains unconfirmed.",
            ("EXC-04",),
            (_ref("/outside_permitted_geography"),),
            interpretations=("INT-08",),
        )
    for name, rule_id, code in [
        ("intoxicated_driving", "EXC-01", "intoxicated_driving_exclusion"),
        ("illegal_racing", "EXC-02", "illegal_racing_exclusion"),
        ("intentional_damage", "EXC-03", "intentional_damage_exclusion"),
        ("outside_permitted_geography", "EXC-04", "geographic_exclusion"),
    ]:
        value = (
            geo
            if name == "outside_permitted_geography"
            else checks.reconcile_observation(observations, name)
        )
        obs = observations.get(name)
        refs = obs.evidence if obs else (_ref("/outside_permitted_geography"),)
        if value is True:
            checks.exclusions.add(rule_id)
            checks.risk(
                code,
                f"Reported {name.replace('_', ' ')} falls under a supplied exclusion.",
                (rule_id,),
                refs,
                interpretations=("INT-08",) if rule_id == "EXC-04" else (),
            )
        elif obs is not None and value is None:
            checks.potential_exclusion = True
            checks.risk(
                "potential_" + code,
                "A reported exclusion indicator remains unresolved.",
                (rule_id,),
                refs,
            )


def _record_fraud_indicators(checks, observations, prior, lower_bound, threshold, weak_damage):
    if (prior if prior is not None else lower_bound) >= threshold:
        count = str(prior) if prior is not None else f"at least {lower_bound} observed"
        checks.risk(
            "repeated_claims",
            f"History has {count} prior claims in twelve months; threshold is {threshold}.",
            ("ROUTE-03",),
            (_ref("/customer_claim_history"),),
            fraud=True,
            interpretations=("INT-05",),
        )
    if checks.reconcile_observation(observations, "severe_damage") is True and weak_damage:
        checks.risk(
            "severe_damage_weak_evidence",
            "Severe damage has weak submitted/required damage evidence.",
            ("ROUTE-03",),
            observations["severe_damage"].evidence + (_ref("/documents_submitted"),),
            fraud=True,
            interpretations=("INT-07", "INT-10"),
        )
    if checks.reconcile_observation(observations, "suspicious_pattern") is True:
        checks.risk(
            "suspicious_pattern",
            "Grounded observation: suspicious pattern.",
            ("ROUTE-03",),
            observations["suspicious_pattern"].evidence,
            fraud=True,
            interpretations=("INT-07",),
        )


def evaluate_claim(
    claim: ClaimInput,
    *,
    facts: ClaimFacts | None = None,
    registry: PolicyRegistry | None = None,
    effective_policy: EffectivePolicy | None = None,
) -> PolicyCheckResult:
    """Calculate preliminary policy findings from structured input and facts.

    This function makes no model call. It checks event coverage, exclusions,
    filing dates, documents, history, and risk indicators, then applies the
    effective policy's route precedence. Narrative facts supplement the claim's
    structured fields; a disagreement can require clarification.

    Args:
        claim: Original ``ClaimInput``, including dates, documents, and history.
        facts: Validated narrative observations, if available.
        registry: Loaded policy registry; loaded here when omitted.
        effective_policy: Run-specific policy, including any history-threshold
            override; derived from the registry when omitted.

    Returns:
        A ``PolicyCheckResult`` with coverage, gaps, risks, remarks, and route.

    Raises:
        ValueError: The supplied facts or effective policy do not match the
            original claim and policy registry.
    """
    registry = registry or load_policy()
    effective = effective_policy or registry.effective()
    if effective != registry.effective(
        repeated_claims_threshold=effective.repeated_claims_threshold
    ):
        raise ValueError("Effective policy does not match the supplied registry")
    if facts is not None:
        validate_facts(claim, facts)
    checks = _Findings()
    observations = (
        {o.name: o for o in facts.observations if o.name not in DEFERRED_NARRATIVE_OBSERVATIONS}
        if facts
        else {}
    )
    if facts is None:
        checks.need(
            "narrative_interpretation",
            "Obtain a grounded review of the claim narrative.",
            ("ROUTE-02",),
            (_ref("/claim_description"),),
            interpretations=("INT-09",),
        )
    if claim.claim_description is None:
        checks.need(
            "claim_description",
            "Provide the incident description.",
            ("ROUTE-02",),
            (_ref("/claim_description"),),
        )
    event = claim.event_type
    if facts and facts.event_type is not None:
        if event is not None and event != facts.event_type:
            checks.risk(
                "conflicting_event_type",
                "Structured and interpreted event types conflict.",
                ("ROUTE-02",),
                (_ref("/event_type"),) + facts.event_evidence,
                state="conflict",
            )
            event = None
        else:
            event = facts.event_type
    covered = {r.key: r.id for r in registry.source_rules if r.category == "covered_event"}
    if event not in covered:
        checks.need(
            "event_type",
            "Clarify the event and its policy applicability.",
            ("ROUTE-02",),
            (_ref("/event_type"),),
            interpretations=("INT-09",),
        )

    third_party = _resolve_third_party(claim, event, observations, checks)
    _record_exclusions(claim, observations, checks)
    delay = _filing(claim, checks, effective.operational.late_submission_limit_days)
    weak_damage = _documents(claim, event, third_party, effective.operational, checks)
    prior, lower_bound = _history(claim, checks, effective.operational.history_window_months)
    _record_fraud_indicators(
        checks, observations, prior, lower_bound, effective.repeated_claims_threshold, weak_damage
    )
    if checks.exclusions:
        coverage = "Not covered"
    elif event not in covered:
        coverage = "Cannot determine"
    elif checks.potential_exclusion:
        coverage = "Possibly covered"
    else:
        coverage = "Likely covered"
    candidates = {
        "Rejection review": bool(checks.exclusions),
        "Fraud review": bool(checks.fraud_codes),
        "Manual review": bool(checks.missing or checks.risks or event not in covered),
        "Standard processing": True,
    }
    route = next(route for route in effective.operational.route_precedence if candidates[route])
    route_rule = next(
        r.id
        for r in registry.source_rules
        if r.category == "routing" and r.key == route.lower().replace(" ", "_")
    )
    reasons = [f"Initial coverage: {coverage}; event: {event or 'unknown'}."]
    reasons.extend(f.message for f in checks.risks.values())
    reasons.extend(f.message for f in checks.missing.values())
    reasons.append(f"Recommend {route}; final decisions remain with a claim officer.")
    result = PolicyCheckResult(
        claim_id=claim.claim_id,
        policy=effective,
        effective_policy_fingerprint=effective.fingerprint,
        narrative_interpretation=facts.interpretation_source if facts else "unavailable",
        initial_coverage_assessment=coverage,
        recommended_routing=route,
        routing_rule_id=route_rule,
        coverage_rule_ids=tuple(sorted(checks.exclusions))
        or ((covered[event],) if event in covered else ()),
        missing_information=tuple(checks.missing.values()),
        risk_flags=tuple(checks.risks.values()),
        matched_exclusion_ids=tuple(sorted(checks.exclusions)),
        remarks=tuple(checks.remarks),
        filing_delay_days=delay,
        prior_claims_12m=prior,
        prior_claims_lower_bound=lower_bound,
        reasoning_components=tuple(reasons),
    )
    allowed_rules = {r.id for r in registry.source_rules}
    allowed_ints = {i.id for i in registry.interpretations}
    payload = claim.model_dump(mode="json")
    for finding in (*result.missing_information, *result.risk_flags):
        if (
            not set(finding.source_rule_ids) <= allowed_rules
            or not set(finding.interpretation_ids) <= allowed_ints
        ):
            raise ValueError("A rule result contains an invalid policy reference")
        for evidence in finding.evidence:
            resolve_pointer(payload, evidence.source_pointer)
    return result
