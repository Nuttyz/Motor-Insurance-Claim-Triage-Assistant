"""Read-only inventory checks for the selected local Ollama model."""

import asyncio

import httpx
from pydantic import Field, ValidationError

from claim_triage.config import Settings
from claim_triage.schemas import Contract, Fingerprint, ShortText


class LocalRuntime(Contract):
    version: ShortText
    model_name: ShortText
    model_digest: Fingerprint
    model_size_bytes: int = Field(gt=0, strict=True)
    quantization: ShortText | None = None


class LocalRuntimeError(Exception):
    """Only a safe code, never a raw server body or connection exception."""


async def inspect_local_runtime(settings: Settings) -> LocalRuntime:
    if settings.llm_provider != "ollama":
        raise LocalRuntimeError("local_provider_required")
    try:
        async with asyncio.timeout(min(10, settings.request_timeout_seconds)):
            async with httpx.AsyncClient(
                base_url=settings.ollama_base_url,
                trust_env=False,
                follow_redirects=False,
            ) as client:
                version = await client.get("/api/version")
                models = await client.get("/api/tags")
                version.raise_for_status()
                models.raise_for_status()
                inventory = models.json()["models"]
                if not isinstance(inventory, list) or not all(
                    isinstance(m, dict) for m in inventory
                ):
                    raise LocalRuntimeError("invalid_local_runtime_response")
                model = next((m for m in inventory if m.get("name") == settings.model_name), None)
                if model is None:
                    raise LocalRuntimeError("local_model_not_found")
                return LocalRuntime(
                    version=version.json()["version"],
                    model_name=model["name"],
                    model_digest=model["digest"],
                    model_size_bytes=model["size"],
                    quantization=(model.get("details") or {}).get("quantization_level"),
                )
    except (httpx.RequestError, TimeoutError):
        raise LocalRuntimeError("local_runtime_unavailable") from None
    except httpx.HTTPStatusError:
        raise LocalRuntimeError("local_runtime_http_error") from None
    except (ValueError, KeyError, TypeError, AttributeError, ValidationError):
        raise LocalRuntimeError("invalid_local_runtime_response") from None
