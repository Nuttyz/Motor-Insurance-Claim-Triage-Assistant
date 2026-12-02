"""Local adapter tests use synthetic HTTP; real model evidence is saved separately."""

import asyncio
import json
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError
from test_llm import TransportHarness

from claim_triage.config import Settings
from claim_triage.fixtures import load_claim_case
from claim_triage.llm_contracts import InterpretationDraft, LocalObservations
from claim_triage.ollama_provider import OllamaProvider
from claim_triage.provider import ProviderError
from claim_triage.service import triage_claim

ROOT = Path(__file__).parents[1]


def config(**changes):
    return Settings(_env_file=None, llm_provider="ollama", model_name="qwen3:8b", **changes)


def reply(**changes):
    return {
        "model": "qwen3:8b",
        "done": True,
        "done_reason": "stop",
        "message": {
            "role": "assistant",
            "content": json.dumps(
                {
                    "event_type": None,
                    "event_evidence": [],
                    "observations": dict.fromkeys(LocalObservations.model_fields),
                }
            ),
        },
        "prompt_eval_count": 100,
        "eval_count": 50,
        **changes,
    }


def generate(handler):
    async def run():
        async with httpx.AsyncClient(
            base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler)
        ) as client:
            return await OllamaProvider(config(), client=client).generate(
                response_model=InterpretationDraft,
                instructions="Trusted policy",
                payload={"CLAIM_DATA": {}},
                timeout_seconds=3,
            )

    return asyncio.run(run())


def local_harness(number=1):
    harness = TransportHarness(number)

    async def handler(request):
        body = json.loads(request.content)
        assert request.url.host == "127.0.0.1" and request.url.path == "/api/chat"
        assert "authorization" not in request.headers
        assert body["stream"] is False and body["think"] is False
        assert body["options"] == {"temperature": 0, "num_ctx": 16384, "num_predict": 4096}
        transformed = httpx.Request(
            "POST",
            "https://synthetic.invalid",
            json={
                "input": [{"content": body["messages"][-1]["content"]}],
                "text": {
                    "format": {
                        "name": "InterpretationDraft"
                        if body["format"]["title"] == "LocalInterpretationDraft"
                        else "ExplanationDraft"
                    }
                },
            },
        )
        value = json.loads((await harness(transformed)).content)
        content = json.loads(value["output"][0]["content"][0]["text"])
        if body["format"]["title"] == "LocalInterpretationDraft":
            observations = dict.fromkeys(LocalObservations.model_fields)
            for item in content["observations"]:
                observations[item["name"]] = {
                    "value": item["value"],
                    "evidence": [
                        {key: ref[key] for key in ("source_pointer", "quote")}
                        for ref in item["evidence"]
                    ],
                }
            content["observations"] = observations
            content["event_evidence"] = [
                {key: ref[key] for key in ("source_pointer", "quote")}
                for ref in content["event_evidence"]
            ]
        elif body["format"]["title"] == "LocalExplanationDraft":
            content["references"] = {
                ref["output_pointer"].lstrip("/"): {
                    "source_rule_ids": ref["source_rule_ids"],
                    "interpretation_ids": ref["interpretation_ids"],
                    "evidence": [
                        {key: item[key] for key in ("source_pointer", "quote")}
                        for item in ref["evidence"]
                    ],
                }
                for ref in content["references"]
            }
        return httpx.Response(
            200,
            json=reply(message={"role": "assistant", "content": json.dumps(content)}),
        )

    return handler


@pytest.mark.parametrize("number", range(1, 6))
def test_two_stage_local_workflow(number):
    handler = local_harness(number)

    async def run():
        async with httpx.AsyncClient(
            base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler)
        ) as client:
            return await triage_claim(
                load_claim_case(ROOT / f"data/cases/case_{number}.json"),
                config(),
                provider=OllamaProvider(config(), client=client),
            )

    result = asyncio.run(run())
    assert result.output.metadata.provider == "ollama"
    assert result.output.metadata.provider_requests == 2
    assert result.output.metadata.usage.total_tokens == 300
    assert result.provider_configuration["context_length"] == 16384
    assert (
        result.output.recommended_routing
        == {
            1: "Manual review",
            2: "Rejection review",
            3: "Manual review",
            4: "Fraud review",
            5: "Manual review",
        }[number]
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://ollama.com",
        "http://example.com",
        "http://127.0.0.1@evil.com",
        "http://user:password@localhost:11434",
        "http://localhost:11434/path",
    ],
)
def test_local_config_rejects_nonlocal_or_credential_urls(url):
    with pytest.raises(ValidationError):
        config(ollama_base_url=url)


def test_local_config_needs_no_key_and_rejects_cloud_models():
    assert config(openai_api_key="").missing_api_settings() == []
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="ollama", model_name="example:cloud")


@pytest.mark.parametrize(
    "status,code,retryable",
    [
        (401, "authentication_failed", False),
        (403, "permission_denied", False),
        (404, "local_model_not_found", False),
        (500, "local_provider_http_error", True),
        (302, "local_provider_http_error", False),
        (400, "local_provider_http_error", False),
    ],
)
def test_local_errors_are_sanitized(status, code, retryable):
    with pytest.raises(ProviderError) as exc:
        generate(lambda request: httpx.Response(status, text="private synthetic details"))
    assert exc.value.code == code and exc.value.retryable is retryable
    assert "private" not in str(exc.value)


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"done": False}, "incomplete_response"),
        ({"done_reason": "length"}, "incomplete_response"),
        ({"model": "another"}, "unexpected_model"),
        ({"message": {"role": "assistant", "content": "not json"}}, "invalid_structured_output"),
        ({"message": {"role": "assistant", "tool_calls": [{}]}}, "unexpected_tool_output"),
    ],
)
def test_invalid_local_responses_fail_closed(changes, code):
    with pytest.raises(ProviderError) as exc:
        generate(lambda request: httpx.Response(200, json=reply(**changes)))
    assert exc.value.code == code


def test_missing_counts_are_unknown():
    result = generate(lambda request: httpx.Response(200, json=reply(eval_count=None)))
    assert result.usage is None


def test_connection_failure_is_retryable():
    def handler(request):
        raise httpx.ConnectError("private details", request=request)

    with pytest.raises(ProviderError) as exc:
        generate(handler)
    assert exc.value.code == "connection_failed" and exc.value.retryable


def test_service_selects_local_provider_without_openai(monkeypatch):
    import claim_triage.ollama_provider as local
    import claim_triage.service as service

    def forbidden(*args, **kwargs):
        pytest.fail("OpenAI must not be created for local inference")

    monkeypatch.setattr(service, "OpenAIProvider", forbidden)

    class Sentinel(Exception):
        pass

    def selected(settings):
        assert settings.llm_provider == "ollama"
        raise Sentinel

    monkeypatch.setattr(local, "OllamaProvider", selected)
    with pytest.raises(Sentinel):
        asyncio.run(
            service.triage_claim(load_claim_case(ROOT / "data/cases/case_1.json"), config())
        )


def test_local_transport_preserves_invalid_quote_for_common_rejection():
    from claim_triage.facts import ClaimFacts, validate_facts
    from claim_triage.llm_contracts import LocalInterpretationDraft

    claim = load_claim_case(ROOT / "data/cases/case_1.json")
    draft = LocalInterpretationDraft.model_validate(
        {
            "event_type": "collision",
            "event_evidence": [{"source_pointer": "/claim_description", "quote": "fabricated"}],
            "observations": dict.fromkeys(LocalObservations.model_fields),
        }
    ).common_draft()
    assert draft.event_evidence[0].quote == "fabricated"
    with pytest.raises(ValueError, match="absent"):
        validate_facts(
            claim,
            ClaimFacts(claim_id=claim.claim_id, interpretation_source="llm", **draft.model_dump()),
        )


def test_local_observation_does_not_coerce_boolean_strings():
    from claim_triage.llm_contracts import LocalObservation

    with pytest.raises(ValidationError):
        LocalObservation(
            value="true", evidence=[{"source_pointer": "/claim_description", "quote": "x"}]
        )


def test_remote_adapter_cannot_be_constructed_with_local_selection():
    from claim_triage.provider import ConfigurationError, OpenAIProvider

    with pytest.raises(ConfigurationError, match="not the selected"):
        OpenAIProvider(config(openai_api_key="synthetic-test-key"))
