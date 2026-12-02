"""One real OpenAI Responses adapter with explicit structured-output validation."""

import json
from dataclasses import dataclass
from typing import Protocol

from openai import (
    APIConnectionError,
    APIResponseValidationError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from claim_triage.config import Settings
from claim_triage.schemas import TokenUsage


class ProviderError(Exception):
    """Safe error code; provider payloads, prompts, and credentials are never echoed."""

    def __init__(self, code: str, *, retryable: bool = False, request_attempted: bool = True):
        self.code = code
        self.retryable = retryable
        self.request_attempted = request_attempted
        super().__init__(code)


class ConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class ProviderReply:
    value: BaseModel
    response_id: str | None
    model_name: str | None
    usage: TokenUsage | None
    response_schema_sha256: str | None = None


class StructuredProvider(Protocol):
    async def generate(
        self,
        *,
        response_model: type[BaseModel],
        instructions: str,
        payload: dict,
        timeout_seconds: float,
    ) -> ProviderReply: ...


def strict_schema(model: type[BaseModel]) -> dict:
    """Responses strict format requires every object field and no extra properties."""
    schema = model.model_json_schema()

    def visit(node):
        if isinstance(node, dict):
            node.pop("default", None)
            if node.get("type") == "object":
                node["additionalProperties"] = False
                node["required"] = list(node.get("properties", {}))
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)

    visit(schema)
    return schema


class OpenAIProvider:
    def __init__(self, settings: Settings, *, client: AsyncOpenAI | None = None):
        if settings.llm_provider != "openai":
            raise ConfigurationError("OpenAI is not the selected provider")
        missing = settings.missing_api_settings()
        if missing:
            raise ConfigurationError(
                "Configure " + ", ".join(missing) + " locally before live calls"
            )
        self.settings = settings
        self._owns_client = client is None
        self._client = client or AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            base_url="https://api.openai.com/v1",
            max_retries=0,
            timeout=settings.request_timeout_seconds,
        )

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.close()

    async def generate(self, *, response_model, instructions, payload, timeout_seconds):
        try:
            response = await self._client.responses.create(
                model=self.settings.model_name,
                instructions=instructions,
                input=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": response_model.__name__,
                        "schema": strict_schema(response_model),
                        "strict": True,
                    }
                },
                tools=[],
                tool_choice="none",
                store=False,
                truncation="disabled",
                max_output_tokens=self.settings.max_output_tokens,
                timeout=timeout_seconds,
            )
        except AuthenticationError:
            raise ProviderError("authentication_failed") from None
        except PermissionDeniedError:
            raise ProviderError("permission_denied") from None
        except RateLimitError as exc:
            if (
                exc.code
                in {"insufficient_quota", "credit_balance_exhausted", "billing_hard_limit_reached"}
                or getattr(exc, "type", None) == "insufficient_quota"
            ):
                raise ProviderError("quota_exceeded") from None
            raise ProviderError("rate_limited", retryable=True) from None
        except APITimeoutError:
            raise ProviderError("provider_timeout", retryable=True) from None
        except APIConnectionError:
            raise ProviderError("connection_failed", retryable=True) from None
        except APIStatusError as exc:
            raise ProviderError("provider_http_error", retryable=exc.status_code >= 500) from None
        except APIResponseValidationError:
            raise ProviderError("invalid_provider_response") from None
        if response.status != "completed":
            raise ProviderError(
                "incomplete_response" if response.status == "incomplete" else "response_failed"
            )
        texts = []
        for item in response.output:
            if item.type == "reasoning":
                continue
            if item.type != "message":
                raise ProviderError("unexpected_tool_output")
            for content in item.content:
                if content.type == "refusal":
                    raise ProviderError("refusal")
                if content.type == "output_text":
                    texts.append(content.text)
        if not texts:
            raise ProviderError("missing_structured_output")
        try:
            value = response_model.model_validate_json("".join(texts))
            usage = (
                TokenUsage(
                    input_tokens=response.usage.input_tokens,
                    output_tokens=response.usage.output_tokens,
                    total_tokens=response.usage.total_tokens,
                )
                if response.usage
                else None
            )
        except (ValueError, ValidationError):
            raise ProviderError("invalid_structured_output") from None
        return ProviderReply(
            value=value, response_id=response.id, model_name=response.model, usage=usage
        )
