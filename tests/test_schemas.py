"""Synthetic contract tests; these objects are not results of live AI evaluation."""

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import ValidationError

from claim_triage.cli import main
from claim_triage.policy import load_policy
from claim_triage.schemas import (
    OUTPUT_HEADINGS,
    ClaimHistory,
    ClaimInput,
    DocumentEvidence,
    RunMetadata,
    TokenUsage,
    TriageAssessment,
    TriageOutput,
    contract_json_schema,
    render_required_fields,
    validate_output_context,
)


def assessment_data():
    return {
        "claim_summary": "Synthetic unit-test claim; no incident details supplied.",
        "initial_coverage_assessment": "Cannot determine",
        "missing_information": ["Incident details"],
        "risk_flags": [],
        "recommended_routing": "Manual review",
        "reasoning": "An officer needs incident details before assessing policy applicability.",
        "confidence_level": "Low",
        "confidence_score": 1,
        "confidence_rationale": "Material incident facts are unknown.",
    }


def metadata_data():
    effective = load_policy().effective()
    return {
        "claim_id": "UNIT-001",
        "run_id": UUID("00000000-0000-4000-8000-000000000001"),
        "generated_at": datetime(2026, 12, 1, tzinfo=UTC),
        "policy": effective,
        "effective_policy_fingerprint": effective.fingerprint,
        "processing_status": "completed",
        "generation_mode": "live_llm",
        "provider": "synthetic-unit-test-provider",
        "model_name": "synthetic-unit-test-model",
        "prompt_version": "unit-test-only",
        "provider_requests": 2,
    }


def test_incomplete_claim_preserves_unknown_inventory_and_history():
    claim = ClaimInput(claim_id="UNIT-001")
    assert claim.documents_submitted is None
    assert claim.customer_claim_history is None
    empty = ClaimInput(claim_id="UNIT-001", documents_submitted=[])
    assert empty.documents_submitted == ()
    zero = ClaimHistory(prior_claim_count=0, observation_window_months=12)
    assert zero.prior_claim_count == 0
    assert ClaimHistory().prior_claim_count is None


def test_input_roundtrip_preserves_original_text_and_dates():
    data = {
        "claim_id": "UNIT-001",
        "incident_date": "2026-11-01",
        "claim_submitted_date": "2026-11-04",
        "claim_description": "  รถ stolen\nfrom parking.  ",
        "documents_submitted": [
            {
                "document_id": "D1",
                "document_type": "damage_photos",
                "original_label": "  original photo label  ",
                "subject": "both_vehicles",
                "quality": "unclear",
            }
        ],
    }
    claim = ClaimInput.model_validate_json(json.dumps(data))
    assert claim.claim_description == data["claim_description"]
    assert claim.documents_submitted[0].original_label == "  original photo label  "
    assert claim.documents_submitted[0].quality == "unclear"
    assert ClaimInput.model_validate_json(claim.model_dump_json()) == claim


@pytest.mark.parametrize(
    "invalid", [True, 1700000000, "2026-1-01", "2026-02-30", "2026-01-01T00:00:00Z"]
)
def test_dates_reject_non_calendar_inputs(invalid):
    with pytest.raises(ValidationError):
        ClaimInput(claim_id="UNIT-001", incident_date=invalid)


def test_submission_before_incident_rejected():
    with pytest.raises(ValidationError):
        ClaimInput(
            claim_id="UNIT-001", incident_date="2026-11-02", claim_submitted_date="2026-11-01"
        )


@pytest.mark.parametrize("invalid", [-1, True, 2.5, "3"])
def test_claim_counts_reject_coercion_and_negative_values(invalid):
    with pytest.raises(ValidationError):
        ClaimHistory(prior_claim_count=invalid)


def test_duplicate_records_and_documents_rejected():
    with pytest.raises(ValidationError):
        ClaimHistory(claim_records=[{"claim_id": "OLD"}, {"claim_id": "OLD"}])
    doc = {"document_id": "D1", "document_type": "police_report"}
    with pytest.raises(ValidationError):
        ClaimInput(claim_id="UNIT-001", documents_submitted=[doc, doc])


def test_unsubmitted_documents_cannot_have_quality_assessments():
    with pytest.raises(ValidationError):
        DocumentEvidence(
            document_id="D1", document_type="damage_photos", status="missing", quality="adequate"
        )


def test_history_records_may_include_current_claim_for_later_filtering():
    claim = ClaimInput(
        claim_id="UNIT-001",
        customer_claim_history={
            "claim_records": [{"claim_id": "UNIT-001", "submitted_date": "2026-11-01"}],
            "records_completeness": "complete",
        },
    )
    assert claim.customer_claim_history.claim_records[0].claim_id == claim.claim_id


def test_provenance_retains_intentional_missing_value():
    claim = ClaimInput(
        claim_id="UNIT-001",
        provenance=[
            {
                "field_pointer": "/late_submission_reason",
                "origin": "user_confirmed_test_interpretation",
                "note": "Intentionally absent in this synthetic scenario.",
            }
        ],
    )
    assert claim.late_submission_reason is None


@pytest.mark.parametrize(
    "pointer", ["/absent", "/documents_submitted/9", "/provenance/0", "/bad~2escape"]
)
def test_unresolvable_provenance_rejected(pointer):
    with pytest.raises(ValidationError):
        ClaimInput(
            claim_id="UNIT-001",
            provenance=[
                {
                    "field_pointer": pointer,
                    "origin": "mocked_background",
                }
            ],
        )


def test_known_late_validity_requires_explicit_assessment_source():
    with pytest.raises(ValidationError):
        ClaimInput(claim_id="UNIT-001", late_reason_validity="invalid")
    claim = ClaimInput(
        claim_id="UNIT-001",
        late_reason_validity="invalid",
        late_reason_assessment_source="Synthetic officer assessment",
    )
    assert claim.late_reason_validity == "invalid"


@pytest.mark.parametrize("field", [field for field, _ in OUTPUT_HEADINGS])
def test_all_seven_output_fields_are_mandatory(field):
    data = assessment_data()
    del data[field]
    with pytest.raises(ValidationError):
        TriageAssessment(**data)


@pytest.mark.parametrize("level,score", [("High", 3), ("Medium", 2), ("Low", 1)])
def test_confidence_mapping_and_no_automatic_missing_document_penalty(level, score):
    data = {**assessment_data(), "confidence_level": level, "confidence_score": score}
    assert TriageAssessment(**data).confidence_score == score
    assert getattr(load_policy().operational.confidence_scores, level) == score
    with pytest.raises(ValidationError):
        TriageAssessment(**{**data, "confidence_score": score % 3 + 1})


@pytest.mark.parametrize(
    "change",
    [
        {"confidence_level": "Normal"},
        {"confidence_score": True},
        {"recommended_routing": "Approved"},
        {"final_decision": "Reject"},
        {"reasoning": "   "},
    ],
)
def test_invalid_output_labels_and_unsupported_fields_rejected(change):
    with pytest.raises(ValidationError):
        TriageAssessment(**{**assessment_data(), **change})


def test_output_roundtrip_and_exact_required_headings():
    output = TriageOutput(**assessment_data(), metadata=metadata_data())
    assert TriageOutput.model_validate_json(output.model_dump_json()) == output
    rendered = render_required_fields(output)
    positions = [rendered.index(f"{heading}:\n") for _, heading in OUTPUT_HEADINGS]
    assert positions == sorted(positions)


def test_label_normalization_preserves_original_and_keeps_report_types_distinct():
    license_doc = DocumentEvidence(document_id="D1", document_type="  Driver's License  ")
    assert license_doc.document_type == "driving_license"
    assert license_doc.original_label == "  Driver's License  "
    police = DocumentEvidence(document_id="D2", document_type="police report")
    assert police.document_type == "police_report"
    with pytest.raises(ValidationError):
        DocumentEvidence(document_id="D3", document_type="police_report.pdf")
    with pytest.raises(ValidationError):
        DocumentEvidence(document_id="D4", document_type="police report", original_label="")


def test_evidence_subjects_and_strict_boolean_inputs_stay_explicit():
    customer = DocumentEvidence(
        document_id="D1", document_type="damage_photos", subject="customer_vehicle"
    )
    assert customer.subject != "third_party_vehicle"
    with pytest.raises(ValidationError):
        ClaimInput(claim_id="UNIT-001", outside_permitted_geography="false")


def test_output_cannot_cite_a_different_registry_snapshot():
    registry = load_policy()
    altered = registry.model_copy(update={"source_policy_version": "different-version"})
    policy = altered.effective()
    output = TriageOutput(
        **assessment_data(),
        metadata={
            **metadata_data(),
            "policy": policy,
            "effective_policy_fingerprint": policy.fingerprint,
        },
    )
    with pytest.raises(ValueError):
        validate_output_context(ClaimInput(claim_id="UNIT-001"), output, registry)


def test_output_threshold_must_match_the_applications_expected_run_configuration():
    registry = load_policy()
    applied = registry.effective(repeated_claims_threshold=4)
    output = TriageOutput(
        **assessment_data(),
        metadata={
            **metadata_data(),
            "policy": applied,
            "effective_policy_fingerprint": applied.fingerprint,
        },
    )
    claim = ClaimInput(claim_id="UNIT-001")
    with pytest.raises(ValueError):
        validate_output_context(claim, output, registry)
    validate_output_context(claim, output, registry, effective_policy=applied)


@pytest.mark.parametrize(
    "change",
    [
        {"human_review_required": False},
        {"generated_at": "2026-12-01T00:00:00"},
        {"provider_requests": 0},
        {"model_name": None},
        {"processing_status": "degraded"},
        {"processing_status": "replay"},
        {"effective_policy_fingerprint": "0" * 64},
    ],
)
def test_audit_metadata_cannot_misrepresent_run_status(change):
    with pytest.raises(ValidationError):
        RunMetadata(**{**metadata_data(), **change})


def test_degraded_response_requires_reason_and_low_confidence():
    data = {
        **metadata_data(),
        "processing_status": "degraded",
        "generation_mode": "deterministic_fallback",
        "provider_requests": 0,
        "fallback_reason": "Synthetic timeout simulation",
    }
    assert TriageOutput(**assessment_data(), metadata=data).metadata.processing_status == "degraded"
    with pytest.raises(ValidationError):
        TriageOutput(
            **{**assessment_data(), "confidence_level": "High", "confidence_score": 3},
            metadata=data,
        )
    del data["fallback_reason"]
    with pytest.raises(ValidationError):
        RunMetadata(**data)


def test_usage_distinguishes_unknown_from_zero_and_checks_totals():
    assert TokenUsage().total_tokens is None
    assert TokenUsage(input_tokens=0, output_tokens=0, total_tokens=0).total_tokens == 0
    with pytest.raises(ValidationError):
        TokenUsage(input_tokens=10, output_tokens=5, total_tokens=99)


def referenced_output(**changes):
    ref = {
        "output_pointer": "/reasoning",
        "source_rule_ids": ["COV-02"],
        "interpretation_ids": ["INT-12"],
        "evidence": [
            {"source_pointer": "/claim_description", "quote": "stolen", "start": 4, "end": 10}
        ],
    }
    ref.update(changes)
    return TriageOutput(**assessment_data(), metadata={**metadata_data(), "references": [ref]})


def test_context_validates_exact_unicode_spans_and_claim_identity():
    claim = ClaimInput(claim_id="UNIT-001", claim_description="รถ: stolen")
    validate_output_context(claim, referenced_output(), load_policy())
    wrong_claim = ClaimInput(claim_id="DIFFERENT", claim_description=claim.claim_description)
    with pytest.raises(ValueError):
        validate_output_context(wrong_claim, referenced_output(), load_policy())


@pytest.mark.parametrize(
    "change",
    [
        {"source_rule_ids": ["COV-99"]},
        {"interpretation_ids": ["INT-99"]},
        {"output_pointer": "/absent"},
        {"evidence": [{"source_pointer": "/absent"}]},
        {"evidence": [{"source_pointer": "/claim_description", "quote": "racing"}]},
        {
            "evidence": [
                {"source_pointer": "/claim_description", "quote": "stolen", "start": 4, "end": 999}
            ]
        },
    ],
)
def test_bad_references_rejected(change):
    claim = ClaimInput(claim_id="UNIT-001", claim_description="รถ: stolen")
    with pytest.raises(ValueError):
        validate_output_context(claim, referenced_output(**change), load_policy())


@pytest.mark.parametrize("name", ["input", "assessment", "output"])
def test_exported_json_schemas_match_models(name):
    path = Path(__file__).parents[1] / "docs" / "schemas" / f"{name}.schema.json"
    exported = json.loads(path.read_text())
    assert exported == contract_json_schema(name)
    assert exported["additionalProperties"] is False


def test_cli_validation_is_offline_and_does_not_echo_claim_values(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("REPEATED_CLAIMS_THRESHOLD", "invalid-unrelated-configuration")
    path = tmp_path / "claim.json"
    path.write_text('{"claim_id":"UNIT-001"}')
    assert main(["validate-claim", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["claim_evaluation_performed"] is False
    private = "synthetic-private-value"
    path.write_text(json.dumps({"claim_id": "UNIT-001", "incident_date": private}))
    assert main(["validate-claim", str(path)]) == 2
    assert private not in capsys.readouterr().out


@pytest.mark.parametrize("case", ["absent", "malformed", "oversized"])
def test_cli_rejects_unreadable_malformed_or_oversized_json(tmp_path, capsys, case):
    path = tmp_path / "claim.json"
    if case == "malformed":
        path.write_text("{invalid")
    elif case == "oversized":
        path.write_bytes(b" " * 1_048_577)
    assert main(["validate-claim", str(path)]) == 2
    assert json.loads(capsys.readouterr().out)["claim_valid"] is False


def test_cli_schema_export_ignores_unrelated_api_configuration(monkeypatch, capsys):
    monkeypatch.setenv("LLM_PROVIDER", "invalid-provider")
    assert main(["show-schema", "input"]) == 0
    assert json.loads(capsys.readouterr().out) == contract_json_schema("input")
