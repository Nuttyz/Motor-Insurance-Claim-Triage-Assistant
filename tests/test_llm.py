"""Offline SDK/HTTP integration tests. Synthetic responses are never live evidence."""

import asyncio
import json

import httpx
import pytest
from provider_harness import FAKE_KEY, TransportHarness, api_response, run_harness, settings

from claim_triage.llm_contracts import InterpretationDraft, WritingDraft
from claim_triage.policy import load_policy
from claim_triage.provider import ConfigurationError, OpenAIProvider, strict_schema
from claim_triage.service import LLMIntegrationError


@pytest.mark.parametrize(
    "number,route",
    [
        (1, "Manual review"),
        (2, "Rejection review"),
        (3, "Manual review"),
        (4, "Fraud review"),
        (5, "Manual review"),
    ],
)
def test_two_real_sdk_stages_assemble_verified_outputs_with_mock_http(number, route):
    harness = TransportHarness(number)
    run = run_harness(harness)
    assert run.output.recommended_routing == route
    assert run.interpreted_facts.interpretation_source == "llm"
    assert len(harness.requests) == run.output.metadata.provider_requests == 2
    assert run.output.metadata.usage.total_tokens == 300 and run.usage_complete
    assert [call.stage for call in run.calls] == ["interpret", "explain"]
    assert run.output.metadata.human_review_required is True
    assert FAKE_KEY not in run.model_dump_json()
    assert set(r.output_pointer for r in run.output.metadata.references) >= {
        "/claim_summary",
        "/reasoning",
        "/confidence_rationale",
        "/recommended_routing",
    }
    for body in harness.requests:
        assert body["store"] is False and body["tools"] == [] and body["tool_choice"] == "none"
        assert body["truncation"] == "disabled"
        assert body["text"]["format"]["strict"] is True
        serialized = json.dumps(body)
        assert "reference_assessment" not in serialized and FAKE_KEY not in serialized
        assert "SYN-CUSTOMER" not in serialized and "SYN-CASE-" not in serialized


@pytest.mark.parametrize("model", [InterpretationDraft, WritingDraft])
def test_wire_schemas_are_strict_without_changing_application_schemas(model):
    original = model.model_json_schema()
    schema = strict_schema(model)

    def check(node):
        if isinstance(node, dict):
            assert "default" not in node
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node.get("properties", {}))
            for value in node.values():
                check(value)
        elif isinstance(node, list):
            for value in node:
                check(value)

    check(schema)
    assert model.model_json_schema() == original


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "authentication_failed"),
        (403, "permission_denied"),
        (400, "provider_http_error"),
        (404, "provider_http_error"),
    ],
)
def test_provider_errors_are_safe_and_not_retried(status, code):
    async def modify(stage, attempt, value, response):
        return httpx.Response(status, json={"error": {"message": FAKE_KEY, "type": "test_error"}})

    harness = TransportHarness(modify=modify)
    with pytest.raises(LLMIntegrationError) as exc:
        run_harness(harness, config=settings(max_retries=1))
    assert exc.value.code == code and len(harness.requests) == 1
    assert FAKE_KEY not in str(exc.value)
    assert all(FAKE_KEY not in call.model_dump_json() for call in exc.value.calls)


@pytest.mark.parametrize(
    "kind,code",
    [
        ("refusal", "refusal"),
        ("incomplete", "incomplete_response"),
        ("malformed", "invalid_structured_output"),
    ],
)
def test_refusal_incomplete_and_malformed_results_never_complete(kind, code):
    async def modify(stage, attempt, value, response):
        if kind == "refusal":
            return api_response(refusal=True)
        if kind == "incomplete":
            return api_response(value, status="incomplete")
        response["output"][0]["content"][0]["text"] = "{invalid"
        return response

    harness = TransportHarness(modify=modify)
    with pytest.raises(LLMIntegrationError) as exc:
        run_harness(harness)
    assert exc.value.code == code and exc.value.stage == "interpret"
    assert len(harness.requests) == 1


def test_bounded_transient_retries_are_counted_and_unknown_usage_not_fabricated():
    async def modify(stage, attempt, value, response):
        if attempt == 1:
            return httpx.Response(503, json={"error": {"message": "Synthetic temporary outage"}})

    harness = TransportHarness(modify=modify)
    run = run_harness(harness, config=settings(max_retries=1))
    assert len(harness.requests) == run.output.metadata.provider_requests == 4
    assert not run.usage_complete and run.output.metadata.usage is None
    assert [call.status for call in run.calls] == ["failed", "response_completed"] * 2


@pytest.mark.parametrize("error_code", ["insufficient_quota", "credit_balance_exhausted"])
def test_quota_errors_are_not_retried(error_code):
    async def modify(stage, attempt, value, response):
        return httpx.Response(
            429,
            json={
                "error": {
                    "message": "Synthetic exhausted quota",
                    "code": error_code,
                    "type": "insufficient_quota",
                }
            },
        )

    harness = TransportHarness(modify=modify)
    with pytest.raises(LLMIntegrationError) as exc:
        run_harness(harness, config=settings(max_retries=1))
    assert exc.value.code == "quota_exceeded" and len(harness.requests) == 1


def test_deadlines_cancel_slow_requests_and_do_not_start_explanation():
    async def modify(stage, attempt, value, response):
        await asyncio.sleep(1)

    harness = TransportHarness(modify=modify)
    with pytest.raises(LLMIntegrationError) as exc:
        run_harness(
            harness,
            config=settings(
                request_timeout_seconds=0.01, total_timeout_seconds=0.03, max_retries=1
            ),
        )
    assert exc.value.code in {"provider_timeout", "total_deadline_exceeded"}
    assert harness.phase_counts["explain"] == 0 and len(harness.requests) <= 2


def test_no_key_is_a_setup_error_not_a_fake_provider_result():
    with pytest.raises(ConfigurationError):
        OpenAIProvider(settings(openai_api_key="", model_name=""))


@pytest.mark.parametrize(
    "fault,expected_stage",
    [
        ("invented_fact_quote", "interpret"),
        ("hidden_id_citation", "interpret"),
        ("false_metadata", "interpret"),
        ("attempted_reference_override", "explain"),
        ("unsupported_policy_prose", "explain"),
        ("wrong_route_rule_prose", "explain"),
        ("missing_confidence_rationale", "explain"),
        ("wrong_route_prose", "explain"),
        ("wrong_confidence_mapping", "explain"),
        ("attempted_route_override", "explain"),
    ],
)
def test_untrusted_or_inconsistent_drafts_fail_without_completed_output(fault, expected_stage):
    async def modify(stage, attempt, value, response):
        if stage == "interpret" and fault == "invented_fact_quote":
            value["observations"] = [
                {
                    "name": "illegal_racing",
                    "value": True,
                    "evidence": [
                        {"source_pointer": "/claim_description", "quote": "invented racing story"}
                    ],
                }
            ]
        elif stage == "interpret" and fault == "hidden_id_citation":
            value["observations"] = [
                {
                    "name": "illegal_racing",
                    "value": True,
                    "evidence": [{"source_pointer": "/claim_id", "quote": "SYN-CASE-001"}],
                }
            ]
        elif stage == "interpret" and fault == "false_metadata":
            value["interpretation_source"] = "manual_test"
        elif stage == "explain":
            if fault == "attempted_reference_override":
                value["references"] = [{"quote": "invented paid claim"}]
            elif fault == "unsupported_policy_prose":
                value["reasoning"] += " Apply COV-99."
            elif fault == "wrong_route_rule_prose":
                value["reasoning"] += " Apply ROUTE-01."
            elif fault == "missing_confidence_rationale":
                value.pop("confidence_rationale")
            elif fault == "wrong_route_prose":
                value["reasoning"] = "Standard processing is recommended."
            elif fault == "wrong_confidence_mapping":
                value["confidence_score"] = 3
            elif fault == "attempted_route_override":
                value["recommended_routing"] = "Standard processing"
        return api_response(value)

    harness = TransportHarness(modify=modify)
    with pytest.raises(LLMIntegrationError) as exc:
        run_harness(harness)
    assert exc.value.stage == expected_stage
    assert len(harness.requests) == (1 if expected_stage == "interpret" else 2)


def test_unsupported_high_confidence_on_unresolved_late_reason_is_rejected():
    async def modify(stage, attempt, value, response):
        if stage == "explain":
            value.update(confidence_level="High", confidence_score=3)
        return api_response(value)

    with pytest.raises(LLMIntegrationError) as exc:
        run_harness(TransportHarness(5, modify=modify))
    assert exc.value.code == "consistency_failed"


def test_high_confidence_for_explicit_missing_documents_remains_allowed():
    async def modify(stage, attempt, value, response):
        if stage == "explain":
            value.update(confidence_level="High", confidence_score=3)
        return api_response(value)

    run = run_harness(TransportHarness(3, modify=modify))
    assert run.output.confidence_level == "High" and run.output.confidence_score == 3
    assert run.output.remarks == (load_policy().operational.theft_photo_remark,)


def test_missing_usage_is_unknown_and_model_cannot_invent_audit_fields():
    async def modify(stage, attempt, value, response):
        return api_response(value, usage=False)

    run = run_harness(TransportHarness(modify=modify))
    assert run.output.metadata.usage is None and run.usage_complete is False
    assert all(call.usage is None for call in run.calls)
