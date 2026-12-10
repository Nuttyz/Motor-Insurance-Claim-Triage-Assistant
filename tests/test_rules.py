"""Business-rule checks on synthetic inputs; narrative facts are manually supplied."""

import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

from claim_triage.cli import main
from claim_triage.evaluation_cases import load_expectations
from claim_triage.facts import ClaimFacts
from claim_triage.fixtures import load_claim_case
from claim_triage.policy import load_policy
from claim_triage.rules import evaluate_claim
from claim_triage.schemas import ClaimInput

ROOT = Path(__file__).parents[1]


def base_claim(**changes):
    data = {
        "claim_id": "CONTROL-UNRELATED-ID",
        "claim_description": "The vehicle accidentally collided with a fixed barrier.",
        "event_type": "collision",
        "incident_date": "2026-11-10",
        "claim_submitted_date": "2026-11-12",
        "third_party_involved": False,
        "outside_permitted_geography": False,
        "documents_submitted": [
            {
                "document_id": kind,
                "document_type": kind,
                "subject": "customer_vehicle" if kind == "damage_photos" else "unknown",
            }
            for kind in [
                "claim_form",
                "driving_license",
                "vehicle_registration",
                "damage_photos",
                "incident_report",
            ]
        ],
        "customer_claim_history": {
            "prior_claim_count": 0,
            "observation_window_months": 12,
            "as_of_date": "2026-11-12",
        },
    }
    return ClaimInput.model_validate({**data, **changes})


def checked(claim, observations=(), **kwargs):
    facts = ClaimFacts(
        claim_id=claim.claim_id, interpretation_source="manual_test", observations=observations
    )
    return evaluate_claim(claim, facts=facts, **kwargs)


def observation(name, quote, value=True):
    return {
        "name": name,
        "value": value,
        "evidence": [{"source_pointer": "/claim_description", "quote": quote}],
    }


def missing(result):
    return {f.code for f in result.missing_information}


def risks(result):
    return {f.code for f in result.risk_flags}


@pytest.mark.parametrize("number", range(1, 6))
def test_five_scenarios_match_prepared_directions_and_exact_findings(number):
    registry = load_policy()
    target = load_expectations(ROOT / "evaluation/expectations.json", registry).cases[number - 1]
    claim = load_claim_case(ROOT / f"data/cases/case_{number}.json")
    facts = ClaimFacts.model_validate_json(
        (ROOT / f"data/rule_facts/case_{number}.json").read_text()
    )
    result = evaluate_claim(claim, facts=facts, registry=registry)
    assert result.recommended_routing == target.reference_assessment.recommended_routing
    assert result.initial_coverage_assessment in target.allowed_coverage_assessments
    assert missing(result) == set(target.expected_missing_information_codes)
    assert risks(result) == set(target.expected_risk_codes)
    assert result.remarks == target.reference_assessment.remarks
    assert result.human_review_required and result.ai_generated is False


def test_clear_complete_control_uses_standard_processing():
    result = checked(base_claim())
    assert result.recommended_routing == "Standard processing"
    assert result.initial_coverage_assessment == "Likely covered"
    assert not result.risk_flags and not result.missing_information


def test_unreviewed_narrative_never_qualifies_for_standard_processing():
    result = evaluate_claim(
        base_claim(claim_description="The damage occurred during an illegal race.")
    )
    assert result.recommended_routing == "Manual review"
    assert "narrative_interpretation" in missing(result)
    assert not result.matched_exclusion_ids  # No keyword-based exclusion inference.


@pytest.mark.parametrize("event", ["collision", "fire", "flood"])
def test_other_covered_event_types(event):
    result = checked(base_claim(event_type=event))
    assert result.initial_coverage_assessment == "Likely covered"
    assert result.recommended_routing == "Standard processing"


@pytest.mark.parametrize(
    "name,quote,rule",
    [
        ("intoxicated_driving", "driving under the influence of alcohol", "EXC-01"),
        ("illegal_racing", "participating in an illegal race", "EXC-02"),
        ("intentional_damage", "intentionally damaged my vehicle", "EXC-03"),
    ],
)
def test_clear_grounded_exclusions(name, quote, rule):
    claim = base_claim(claim_description=f"I was {quote}.")
    result = checked(claim, [observation(name, quote)])
    assert result.recommended_routing == "Rejection review"
    assert result.initial_coverage_assessment == "Not covered"
    assert result.matched_exclusion_ids == (rule,)


def test_geography_is_applied_only_when_established():
    assert checked(base_claim(outside_permitted_geography=True)).matched_exclusion_ids == (
        "EXC-04",
    )
    assert checked(base_claim(outside_permitted_geography=None)).matched_exclusion_ids == ()


def test_uncertain_or_conflicting_exclusion_uses_manual_review():
    quote = "unclear whether the incident involved racing"
    result = checked(
        base_claim(claim_description=quote), [observation("illegal_racing", quote, None)]
    )
    assert result.recommended_routing == "Manual review"
    assert result.initial_coverage_assessment == "Possibly covered"
    claim = base_claim(claim_description="The vehicle was outside permitted coverage.")
    conflict = checked(
        claim, [observation("outside_permitted_geography", "outside permitted coverage")]
    )
    assert conflict.recommended_routing == "Manual review"
    assert "EXC-04" not in conflict.matched_exclusion_ids


@pytest.mark.parametrize(
    "days,route", [(30, "Standard processing"), (31, "Manual review"), (45, "Manual review")]
)
def test_filing_boundary_and_unknown_late_reason(days, route):
    anchor = date(2026, 11, 12)
    result = checked(base_claim(incident_date=anchor - timedelta(days=days)))
    assert result.filing_delay_days == days
    assert result.recommended_routing == route
    assert ("late_submission_reason" in missing(result)) == (days > 30)


@pytest.mark.parametrize(
    "validity,reason,route",
    [
        ("invalid", None, "Rejection review"),
        ("valid", "Access to the area was officially restricted.", "Standard processing"),
        ("unknown", "Access to the area was restricted.", "Manual review"),
        ("valid", None, "Manual review"),
    ],
)
def test_late_reason_needs_explicit_assessment(validity, reason, route):
    claim = base_claim(
        incident_date="2026-09-28",
        late_submission_reason=reason,
        late_reason_validity=validity,
        late_reason_assessment_source="Synthetic officer assessment"
        if validity != "unknown"
        else None,
    )
    result = checked(claim)
    assert result.recommended_routing == route
    if validity == "unknown":
        assert "late_reason_validity" in missing(result)


def test_conflicting_reported_delay_does_not_establish_clear_late_exclusion():
    result = checked(
        base_claim(
            reported_submission_delay_days=45,
            late_reason_validity="invalid",
            late_reason_assessment_source="Synthetic officer note",
        )
    )
    assert result.recommended_routing == "Manual review"
    assert "EXC-05" not in result.matched_exclusion_ids
    assert "clarify_submission_delay" in missing(result)
    assert result.filing_delay_days is None


def test_reported_delay_and_missing_dates_preserve_uncertainty():
    result = checked(base_claim(incident_date=None, reported_submission_delay_days=45))
    assert result.filing_delay_days == 45 and result.recommended_routing == "Manual review"
    assert "incident_date" in missing(result) and "late_submission_reason" in missing(result)


@pytest.mark.parametrize(
    "count,route", [(2, "Standard processing"), (3, "Fraud review"), (4, "Fraud review")]
)
def test_default_history_threshold(count, route):
    history = {
        "prior_claim_count": count,
        "observation_window_months": 12,
        "as_of_date": "2026-11-12",
    }
    result = checked(base_claim(customer_claim_history=history))
    assert result.prior_claims_12m == count
    assert result.recommended_routing == route


def test_threshold_override_and_rejection_precedence_keep_secondary_flags():
    history = {"prior_claim_count": 3, "observation_window_months": 12, "as_of_date": "2026-11-12"}
    claim = base_claim(customer_claim_history=history)
    policy = load_policy().effective(repeated_claims_threshold=4)
    assert checked(claim, effective_policy=policy).recommended_routing == "Standard processing"
    excluded = base_claim(customer_claim_history=history, outside_permitted_geography=True)
    result = checked(excluded)
    assert result.recommended_routing == "Rejection review"
    assert "repeated_claims" in risks(result)


def test_record_window_excludes_current_old_and_future_claims_and_includes_cutoff():
    records = [
        {"claim_id": "CONTROL-UNRELATED-ID", "submitted_date": "2026-11-12"},
        {"claim_id": "CUTOFF", "submitted_date": "2025-11-12"},
        {"claim_id": "OLD", "submitted_date": "2025-11-11"},
        {"claim_id": "FUTURE", "submitted_date": "2026-11-13"},
        {"claim_id": "SAME-DAY-OTHER", "submitted_date": "2026-11-12"},
    ]
    result = checked(
        base_claim(
            customer_claim_history={
                "observation_window_months": 12,
                "as_of_date": "2026-11-12",
                "claim_records": records,
                "records_completeness": "complete",
            }
        )
    )
    assert result.prior_claims_12m == 2
    assert result.recommended_routing == "Standard processing"


def test_calendar_month_lookback_clamps_leap_day():
    result = checked(
        base_claim(
            incident_date="2024-02-27",
            claim_submitted_date="2024-02-29",
            customer_claim_history={
                "observation_window_months": 12,
                "as_of_date": "2024-02-29",
                "claim_records": [
                    {"claim_id": "IN", "submitted_date": "2023-02-28"},
                    {"claim_id": "OUT", "submitted_date": "2023-02-27"},
                ],
                "records_completeness": "complete",
            },
        )
    )
    assert result.prior_claims_12m == 1


@pytest.mark.parametrize(
    "history",
    [
        None,
        {"prior_claim_count": 1, "observation_window_months": 24, "as_of_date": "2026-11-12"},
        {"prior_claim_count": 0, "observation_window_months": 12},
        {"prior_claim_count": 0, "observation_window_months": 12, "as_of_date": "2025-11-12"},
    ],
)
def test_unknown_unscoped_or_stale_history_is_not_zero(history):
    result = checked(base_claim(customer_claim_history=history))
    assert result.prior_claims_12m is None
    assert result.recommended_routing == "Manual review"
    assert "repeated_claims" not in risks(result)


def test_conflicting_history_is_manual_but_observed_partial_lower_bound_can_trigger():
    records = [{"claim_id": str(i), "submitted_date": f"2026-10-{i + 1:02}"} for i in range(3)]
    conflict = checked(
        base_claim(
            customer_claim_history={
                "prior_claim_count": 0,
                "observation_window_months": 12,
                "as_of_date": "2026-11-12",
                "claim_records": records,
                "records_completeness": "complete",
            }
        )
    )
    assert conflict.recommended_routing == "Manual review"
    assert conflict.prior_claims_12m is None
    assert "repeated_claims" not in risks(conflict)
    partial = checked(
        base_claim(
            customer_claim_history={
                "observation_window_months": 12,
                "as_of_date": "2026-11-12",
                "claim_records": records,
                "records_completeness": "partial",
            }
        )
    )
    assert partial.prior_claims_12m is None and partial.prior_claims_lower_bound == 3
    assert partial.recommended_routing == "Fraud review"


def test_police_report_equivalence_and_theft_deduplication():
    data = base_claim().model_dump()
    data["documents_submitted"] = [
        d for d in data["documents_submitted"] if d["document_type"] != "incident_report"
    ]
    data["documents_submitted"].append({"document_id": "POLICE", "document_type": "police_report"})
    assert checked(ClaimInput.model_validate(data)).recommended_routing == "Standard processing"
    data["event_type"] = "theft"
    data["documents_submitted"] = [
        d
        for d in data["documents_submitted"]
        if d["document_type"] not in {"police_report", "damage_photos"}
    ]
    result = checked(ClaimInput.model_validate(data))
    assert missing(result) == {"police_report"}
    assert result.remarks == (load_policy().operational.theft_photo_remark,)


def test_unknown_inventory_is_not_asserted_missing_and_does_not_prove_fraud():
    result = checked(base_claim(documents_submitted=None))
    assert {item.state for item in result.missing_information} == {"unknown"}
    assert result.recommended_routing == "Manual review" and not result.risk_flags


def test_unknown_photo_submission_is_not_known_weak_evidence():
    data = base_claim(claim_description="The vehicle suffered severe damage.").model_dump()
    next(d for d in data["documents_submitted"] if d["document_type"] == "damage_photos")[
        "status"
    ] = "unknown"
    result = checked(
        ClaimInput.model_validate(data), [observation("severe_damage", "severe damage")]
    )
    assert result.recommended_routing == "Manual review"
    assert "severe_damage_weak_evidence" not in risks(result)


def test_separate_unclear_vehicle_evidence_requests_do_not_overwrite_each_other():
    data = base_claim(third_party_involved=True).model_dump()
    data["documents_submitted"] = list(data["documents_submitted"])
    next(d for d in data["documents_submitted"] if d["document_type"] == "damage_photos")[
        "quality"
    ] = "unclear"
    data["documents_submitted"].extend(
        [
            {"document_id": "CONTACT", "document_type": "third_party_contact"},
            {
                "document_id": "TP",
                "document_type": "damage_evidence",
                "quality": "unclear",
                "subject": "third_party_vehicle",
            },
        ]
    )
    result = checked(ClaimInput.model_validate(data))
    assert missing(result) == {"clearer_damage_evidence", "clearer_third_party_damage_evidence"}


def test_negative_observation_does_not_trigger_keyword_exclusion():
    quote = "I was not participating in an illegal race."
    result = checked(
        base_claim(claim_description=quote), [observation("illegal_racing", quote, False)]
    )
    assert result.recommended_routing == "Standard processing"
    assert not result.matched_exclusion_ids


def test_extracted_event_is_grounded_and_conflicts_do_not_silently_override_input():
    claim = base_claim(claim_description="The vehicle was stolen.")
    facts = ClaimFacts(
        claim_id=claim.claim_id,
        interpretation_source="manual_test",
        event_type="theft",
        event_evidence=[{"source_pointer": "/claim_description", "quote": "stolen"}],
    )
    result = evaluate_claim(claim, facts=facts)
    assert result.initial_coverage_assessment == "Cannot determine"
    assert result.recommended_routing == "Manual review"
    assert "conflicting_event_type" in risks(result)


def test_unknown_evidence_subject_requests_clarification_not_fraud():
    data = base_claim().model_dump()
    next(d for d in data["documents_submitted"] if d["document_type"] == "damage_photos")[
        "subject"
    ] = "unknown"
    result = checked(ClaimInput.model_validate(data))
    assert missing(result) == {"damage_photos_subject"} and not result.risk_flags


def test_shared_photo_satisfies_both_vehicle_requirements():
    data = base_claim(third_party_involved=True).model_dump()
    next(d for d in data["documents_submitted"] if d["document_type"] == "damage_photos")[
        "subject"
    ] = "both_vehicles"
    data["documents_submitted"] = list(data["documents_submitted"])
    data["documents_submitted"].append(
        {"document_id": "CONTACT", "document_type": "third_party_contact"}
    )
    assert checked(ClaimInput.model_validate(data)).recommended_routing == "Standard processing"


def test_third_party_property_event_uses_its_damage_subject_not_invented_customer_damage():
    data = base_claim(
        event_type="third_party_property_damage", third_party_involved=True
    ).model_dump()
    data["documents_submitted"] = list(data["documents_submitted"])
    next(d for d in data["documents_submitted"] if d["document_type"] == "damage_photos")[
        "subject"
    ] = "third_party_vehicle"
    data["documents_submitted"].append(
        {"document_id": "CONTACT", "document_type": "third_party_contact"}
    )
    assert checked(ClaimInput.model_validate(data)).recommended_routing == "Standard processing"


def test_adequate_alternative_evidence_avoids_fraud_from_missing_required_photos_alone():
    data = base_claim(claim_description="The vehicle suffered severe damage.").model_dump()
    data["documents_submitted"] = [
        d for d in data["documents_submitted"] if d["document_type"] != "damage_photos"
    ]
    data["documents_submitted"].append(
        {
            "document_id": "VIDEO",
            "document_type": "damage_evidence",
            "subject": "customer_vehicle",
            "quality": "adequate",
        }
    )
    result = checked(
        ClaimInput.model_validate(data), [observation("severe_damage", "severe damage")]
    )
    assert result.recommended_routing == "Manual review"
    assert "damage_photos" in missing(result)
    assert "severe_damage_weak_evidence" not in risks(result)


def test_optional_theft_photo_absence_has_no_independent_fraud_penalty():
    data = base_claim(
        event_type="theft", claim_description="The recovered vehicle had severe damage."
    ).model_dump()
    data["documents_submitted"] = [
        d for d in data["documents_submitted"] if d["document_type"] != "damage_photos"
    ]
    data["documents_submitted"].append({"document_id": "POLICE", "document_type": "police_report"})
    result = checked(
        ClaimInput.model_validate(data), [observation("severe_damage", "severe damage")]
    )
    assert result.recommended_routing == "Standard processing"
    assert not result.risk_flags and result.remarks


@pytest.mark.parametrize(
    "flag,route",
    [
        ("suspicious_pattern", "Fraud review"),
        ("material_story_inconsistency", "Standard processing"),
        ("conflicting_information", "Standard processing"),
    ],
)
def test_deferred_narrative_labels_cannot_change_routing(flag, route):
    quote = "The incident account contains conflicting descriptions."
    result = checked(base_claim(claim_description=quote), [observation(flag, quote)])
    assert result.recommended_routing == route
    if flag != "suspicious_pattern":
        assert flag not in risks(result)


def test_severe_weak_evidence_triggers_independently_of_history():
    data = base_claim(claim_description="The vehicle suffered severe damage.").model_dump()
    next(d for d in data["documents_submitted"] if d["document_type"] == "damage_photos")[
        "quality"
    ] = "unclear"
    result = checked(
        ClaimInput.model_validate(data), [observation("severe_damage", "severe damage")]
    )
    assert result.recommended_routing == "Fraud review"
    assert risks(result) == {"severe_damage_weak_evidence"}


def test_unknown_event_and_missing_dates_remain_uncertain():
    result = checked(base_claim(event_type=None, incident_date=None, claim_submitted_date=None))
    assert result.initial_coverage_assessment == "Cannot determine"
    assert result.recommended_routing == "Manual review"


@pytest.mark.parametrize("bad", ["wrong_claim", "invented_quote", "bad_span", "provenance"])
def test_invalid_fact_grounding_fails_closed(bad):
    claim = base_claim()
    fact = observation("illegal_racing", "accidentally collided")
    payload = {
        "claim_id": claim.claim_id,
        "interpretation_source": "manual_test",
        "observations": [fact],
    }
    if bad == "wrong_claim":
        payload["claim_id"] = "ANOTHER"
    elif bad == "invented_quote":
        fact["evidence"][0]["quote"] = "invented racing phrase"
    elif bad == "bad_span":
        fact["evidence"][0].update(start=0, end=9999)
    else:
        fact["evidence"][0] = {"source_pointer": "/provenance"}
    with pytest.raises(ValueError):
        evaluate_claim(claim, facts=ClaimFacts.model_validate(payload))


def test_rule_cli_uses_configuration_without_calling_a_provider(monkeypatch, capsys):
    monkeypatch.setenv("REPEATED_CLAIMS_THRESHOLD", "5")
    assert (
        main(
            [
                "check-rules",
                str(ROOT / "data/cases/case_4.json"),
                "--facts",
                str(ROOT / "data/rule_facts/case_4.json"),
            ]
        )
        == 0
    )
    output = json.loads(capsys.readouterr().out)
    assert output["policy"]["repeated_claims_threshold"] == 5
    assert output["ai_generated"] is False
    assert output["recommended_routing"] == "Fraud review"  # Severe + weak evidence still triggers.
    assert "repeated_claims" not in {f["code"] for f in output["risk_flags"]}


@pytest.mark.parametrize("invalid", ["uncited_event", "duplicate_observation", "uncited_fact"])
def test_fact_contract_rejects_missing_grounding_and_duplicate_facts(invalid):
    claim = base_claim()
    payload = {"claim_id": claim.claim_id, "interpretation_source": "manual_test"}
    if invalid == "uncited_event":
        payload["event_type"] = "collision"
    elif invalid == "duplicate_observation":
        payload["observations"] = [observation("severe_damage", "collided")] * 2
    else:
        payload["observations"] = [{"name": "severe_damage", "value": True, "evidence": []}]
    with pytest.raises(ValueError):
        ClaimFacts.model_validate(payload)


def test_policy_check_report_is_reproducible_and_explicitly_non_ai(tmp_path):
    subprocess.run(
        [sys.executable, str(ROOT / "evaluation/check_rules.py"), "--output-dir", str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads((tmp_path / "results.json").read_text())
    assert report["artifact_kind"] == "deterministic_policy_check_results"
    assert report["passed_count"] == report["case_count"] == 5
    assert report["ai_generated"] is False and report["api_requests_made"] == 0
    assert all(
        case["actual_policy_result"]["narrative_interpretation"] == "manual_test"
        for case in report["cases"]
    )
