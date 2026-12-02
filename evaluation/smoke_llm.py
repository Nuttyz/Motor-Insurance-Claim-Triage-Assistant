"""Opt-in live integration smoke run; no mock/replay provider or canned answer path."""

import argparse
import asyncio
import json
from pathlib import Path

import httpx
from pydantic import ValidationError

from claim_triage.config import Settings
from claim_triage.fixtures import load_claim_case
from claim_triage.provider import ConfigurationError
from claim_triage.service import LLMIntegrationError, triage_claim


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=root / "data/cases/case_1.json")
    parser.add_argument("--output-dir", type=Path, default=root / "reports/runs")
    parser.add_argument("--provider", choices=["ollama", "openai"], default="ollama")
    parser.add_argument("--debug-drafts", action="store_true", help="Print synthetic local drafts")
    args = parser.parse_args()
    runtime = None
    try:
        settings = Settings(_env_file=root / ".env")
        if settings.llm_provider != args.provider:
            raise ConfigurationError("Selected provider differs from local configuration")
        if settings.llm_provider == "ollama":
            with httpx.Client(
                base_url=settings.ollama_base_url,
                trust_env=False,
                timeout=10,
                follow_redirects=False,
            ) as client:
                version = client.get("/api/version")
                version.raise_for_status()
                tags = client.get("/api/tags")
                tags.raise_for_status()
                model = next(
                    (m for m in tags.json()["models"] if m["name"] == settings.model_name), None
                )
                if model is None or not model.get("size") or not model.get("digest"):
                    raise ConfigurationError("Download the selected local model first")
                runtime = {"version": version.json()["version"], "model": model}
        claim = load_claim_case(args.case)
        if args.debug_drafts and settings.llm_provider == "ollama":
            from claim_triage.ollama_provider import OllamaProvider

            async def debug_run():
                provider = OllamaProvider(settings)
                original = provider.generate

                async def traced(**kwargs):
                    reply = await original(**kwargs)
                    print(json.dumps({"debug_draft": reply.value.model_dump(mode="json")}))
                    return reply

                provider.generate = traced
                try:
                    return await triage_claim(claim, settings, provider=provider)
                finally:
                    await provider.aclose()

            result = asyncio.run(debug_run())
        else:
            result = asyncio.run(triage_claim(claim, settings))
    except ConfigurationError:
        print(json.dumps({"live_verified": False, "error": "missing_api_configuration"}))
        return 2
    except LLMIntegrationError as exc:
        print(
            json.dumps(
                {
                    "live_verified": False,
                    "stage": exc.stage,
                    "error": exc.code,
                    "provider_requests": len(exc.calls),
                }
            )
        )
        return 1
    except httpx.HTTPError:
        print(json.dumps({"live_verified": False, "error": "local_runtime_unavailable"}))
        return 2
    except (OSError, ValidationError, KeyError, ValueError):
        print(json.dumps({"live_verified": False, "error": "invalid_input_or_configuration"}))
        return 2
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / f"step8_{result.output.metadata.run_id}.json"
    artifact = result.model_dump(mode="json")
    if runtime is not None:
        artifact["local_runtime"] = runtime
    path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "live_verified": result.output.metadata.processing_status == "completed",
                "processing_status": result.output.metadata.processing_status,
                "claim_id": claim.claim_id,
                "routing": result.output.recommended_routing,
                "provider": result.output.metadata.provider,
                "provider_requests": result.output.metadata.provider_requests,
                "output_file": str(path),
            }
        )
    )
    return 0 if result.output.metadata.processing_status == "completed" else 5


if __name__ == "__main__":
    raise SystemExit(main())
