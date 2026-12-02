"""Local-only Ollama structured generation; never falls back to a cloud provider."""

import hashlib
import json

import httpx
from pydantic import ValidationError

from claim_triage.config import Settings
from claim_triage.llm_contracts import (
    InterpretationDraft,
    LocalExplanationDraft,
    LocalInterpretationDraft,
)
from claim_triage.policy import load_policy
from claim_triage.provider import ConfigurationError, ProviderError, ProviderReply, strict_schema
from claim_triage.schemas import TokenUsage


class OllamaProvider:
    def __init__(self, settings: Settings, *, client: httpx.AsyncClient | None = None):
        if settings.llm_provider != "ollama" or settings.missing_api_settings():
            raise ConfigurationError("Configure Ollama and MODEL_NAME locally before inference")
        self.settings = settings
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=settings.ollama_base_url,
            trust_env=False,
            follow_redirects=False,
            timeout=settings.request_timeout_seconds,
        )

    async def aclose(self):
        if self._owns_client:
            await self._client.aclose()

    async def generate(self, *, response_model, instructions, payload, timeout_seconds):
        wire_model = (
            LocalInterpretationDraft
            if response_model is InterpretationDraft
            else LocalExplanationDraft
        )
        schema = strict_schema(wire_model)
        evidence_choices = []

        def collect(value, pointer=""):
            if isinstance(value, dict):
                for key, child in value.items():
                    collect(child, pointer + "/" + key.replace("~", "~0").replace("/", "~1"))
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    collect(child, pointer + "/" + str(index))
            elif value is not None and (not isinstance(value, str) or value.strip()):
                evidence_choices.append(
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "source_pointer": {"type": "string", "const": pointer},
                            "quote": {"const": value if isinstance(value, str) else None},
                        },
                        "required": ["source_pointer", "quote"],
                    }
                )

        collect(payload.get("CLAIM_DATA", {}))
        if evidence_choices:
            schema["$defs"]["LocalEvidence"] = {"anyOf": evidence_choices}
        if wire_model is not LocalInterpretationDraft:
            registry = load_policy()
            for name in ("LocalReference", "LocalReasoningReference"):
                reference = schema["$defs"][name]["properties"]
                reference["source_rule_ids"]["items"] = {
                    "type": "string",
                    "enum": [r.id for r in registry.source_rules],
                }
                reference["interpretation_ids"]["items"] = {
                    "type": "string",
                    "enum": [r.id for r in registry.interpretations],
                }
                if name == "LocalReasoningReference":
                    reference["source_rule_ids"] = {
                        "type": "array",
                        "minItems": 1,
                        "maxItems": 1,
                        "items": {
                            "type": "string",
                            "const": payload["COMPUTED_POLICY_RESULT"]["routing_rule_id"],
                        },
                    }
        try:
            response = await self._client.post(
                "/api/chat",
                json={
                    "model": self.settings.model_name,
                    "messages": [
                        {"role": "system", "content": instructions},
                        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                    ],
                    "format": schema,
                    "stream": False,
                    "think": self.settings.ollama_think,
                    "keep_alive": "10m",
                    "options": {
                        "temperature": 0,
                        "num_ctx": self.settings.ollama_context_length,
                        "num_predict": self.settings.max_output_tokens,
                    },
                },
                timeout=timeout_seconds,
            )
        except httpx.TimeoutException:
            raise ProviderError("provider_timeout", retryable=True) from None
        except httpx.RequestError:
            raise ProviderError("connection_failed", retryable=True) from None
        if response.status_code == 404:
            raise ProviderError("local_model_not_found")
        if response.status_code != 200:
            raise ProviderError(
                "local_provider_http_error",
                retryable=response.status_code == 429 or response.status_code >= 500,
            )
        try:
            data = response.json()
            if not isinstance(data, dict) or data.get("error"):
                raise ProviderError("invalid_provider_response")
            if data.get("done") is not True or data.get("done_reason") != "stop":
                raise ProviderError("incomplete_response")
            if data.get("model") != self.settings.model_name:
                raise ProviderError("unexpected_model")
            message = data["message"]
            if message.get("role") != "assistant" or message.get("tool_calls"):
                raise ProviderError("unexpected_tool_output")
            value = wire_model.model_validate_json(message["content"])
            if isinstance(value, (LocalInterpretationDraft, LocalExplanationDraft)):
                value = value.common_draft()
            counts = [data.get("prompt_eval_count"), data.get("eval_count")]
            usage = None
            if all(type(count) is int and count >= 0 for count in counts):
                usage = TokenUsage(
                    input_tokens=counts[0], output_tokens=counts[1], total_tokens=sum(counts)
                )
        except (KeyError, TypeError, AttributeError, ValueError, ValidationError):
            raise ProviderError("invalid_structured_output") from None
        return ProviderReply(
            value=value,
            response_id=None,
            model_name=data["model"],
            usage=usage,
            response_schema_sha256=hashlib.sha256(
                json.dumps(schema, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
        )
