"""Synthetic provider responses and offline HTTP harnesses for integration tests."""

import asyncio
import json
from pathlib import Path

import httpx
from openai import AsyncOpenAI

from claim_triage.config import Settings
from claim_triage.fixtures import load_claim_case
from claim_triage.llm_contracts import LocalObservations
from claim_triage.provider import OpenAIProvider
from claim_triage.service import triage_claim

ROOT = Path(__file__).parents[1]
SECRET = "synthetic-unused-secret-for-cli-tests"
FAKE_KEY = "synthetic-api-key-not-real"


def settings(**changes):
    return Settings(
        _env_file=None,
        **{
            "openai_api_key": FAKE_KEY,
            "model_name": "synthetic-test-model",
            "max_retries": 0,
            "max_corrections": 0,
            **changes,
        },
    )


def api_response(value=None, *, status="completed", refusal=False, usage=True):
    content = (
        [{"type": "refusal", "refusal": "Synthetic refusal; private details omitted"}]
        if refusal
        else [{"type": "output_text", "text": json.dumps(value), "annotations": [], "logprobs": []}]
    )
    return {
        "id": "resp_synthetic_unit_test",
        "object": "response",
        "created_at": 0,
        "status": status,
        "model": "synthetic-test-model-snapshot",
        "output": [
            {
                "type": "message",
                "id": "msg_synthetic",
                "role": "assistant",
                "status": "completed",
                "content": content,
            }
        ],
        "usage": {
            "input_tokens": 100,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens": 50,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": 150,
        }
        if usage
        else None,
    }


def _interpretation_draft(number):
    data = json.loads((ROOT / f"data/rule_facts/case_{number}.json").read_text())
    return {key: data[key] for key in ["event_type", "event_evidence", "observations"]}


def _writing_draft(payload):
    claim = payload["CLAIM_DATA"]
    result = payload["COMPUTED_POLICY_RESULT"]
    return {
        "claim_summary": "Synthetic SDK-test summary: " + claim["claim_description"],
        "reasoning": " ".join(result["reasoning_components"]),
        "confidence_level": "Medium",
        "confidence_score": 2,
        "confidence_rationale": "Synthetic confidence based on cited facts.",
    }


class TransportHarness:
    def __init__(self, number=1, modify=None):
        self.number, self.modify = number, modify
        self.requests = []
        self.phase_counts = {"interpret": 0, "explain": 0}

    async def __call__(self, request):
        body = json.loads(request.content)
        payload = json.loads(body["input"][0]["content"])
        stage = (
            "interpret" if body["text"]["format"]["name"] == "InterpretationDraft" else "explain"
        )
        self.phase_counts[stage] += 1
        self.requests.append(body)
        if stage == "interpret":
            value = _interpretation_draft(self.number)
        else:
            value = _writing_draft(payload)
        response = api_response(value)
        if self.modify:
            changed = await self.modify(stage, self.phase_counts[stage], value, response)
            if isinstance(changed, httpx.Response):
                return changed
            if changed is not None:
                response = changed
        return httpx.Response(200, json=response)


def run_harness(harness, *, config=None, allow_degraded=False, claim=None):
    async def scenario():
        config_used = config or settings()
        async with AsyncOpenAI(
            api_key=FAKE_KEY,
            max_retries=0,
            base_url="https://api.openai.com/v1",
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(harness)),
        ) as client:
            provider = OpenAIProvider(config_used, client=client)
            return await triage_claim(
                claim or load_claim_case(ROOT / f"data/cases/case_{harness.number}.json"),
                config_used,
                provider=provider,
                allow_degraded=allow_degraded,
            )

    return asyncio.run(scenario())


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
                    "event": None,
                    "observations": dict.fromkeys(LocalObservations.model_fields),
                }
            ),
        },
        "prompt_eval_count": 100,
        "eval_count": 50,
        **changes,
    }


def local_harness(number=1):
    async def handler(request):
        body = json.loads(request.content)
        assert request.url.host == "127.0.0.1" and request.url.path == "/api/chat"
        assert "authorization" not in request.headers
        assert body["stream"] is False and body["think"] is False
        assert body["options"] == {"temperature": 0, "num_ctx": 16384, "num_predict": 4096}
        payload = json.loads(body["messages"][-1]["content"])
        if body["format"]["title"] == "LocalInterpretationDraft":
            content = _interpretation_draft(number)
            observations = dict.fromkeys(LocalObservations.model_fields)
            for item in content["observations"]:
                observations[item["name"]] = {
                    "value": "unresolved"
                    if item["value"] is None
                    else "present"
                    if item["value"]
                    else "explicitly_denied",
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
            event_type = content.pop("event_type")
            evidence = content.pop("event_evidence")
            content["event"] = (
                {"event_type": event_type, "evidence": evidence} if event_type else None
            )
        else:
            content = _writing_draft(payload)
            if body["format"]["title"] == "LocalWritingDraft":
                content.pop("confidence_score")
                content["explanation"] = content.pop("reasoning")
        return httpx.Response(
            200,
            json=reply(message={"role": "assistant", "content": json.dumps(content)}),
        )

    return handler
