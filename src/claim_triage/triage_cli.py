"""Single-case local inference and explicit, non-overwriting exports."""

import asyncio
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Literal, Self

from pydantic import ValidationError, model_validator

from claim_triage import __version__
from claim_triage.config import Settings
from claim_triage.local_runtime import LocalRuntime, LocalRuntimeError, inspect_local_runtime
from claim_triage.policy import PolicyRegistryError
from claim_triage.provider import ConfigurationError
from claim_triage.schemas import ClaimInput, Contract, render_required_fields
from claim_triage.service import LLMIntegrationError, LLMRun, degraded_claim, triage_claim

MAX_INPUT_BYTES = 1_048_576


class CliRunArtifact(Contract):
    artifact_kind: Literal["claim_triage_cli_run"] = "claim_triage_cli_run"
    artifact_version: Literal["1.0.0", "2.0.0"] = "1.0.0"
    application_version: str = __version__
    claim: ClaimInput
    local_runtime: LocalRuntime | None
    run: LLMRun

    @model_validator(mode="after")
    def check_identity(self) -> Self:
        metadata = self.run.output.metadata
        if (
            metadata.provider != "ollama"
            or metadata.processing_status not in {"completed", "degraded"}
            or (self.local_runtime is None and metadata.processing_status != "degraded")
            or (
                self.local_runtime is not None
                and metadata.model_name != self.local_runtime.model_name
            )
            or metadata.claim_id != self.claim.claim_id
            or self.run.input_sha256
            != hashlib.sha256(self.claim.model_dump_json().encode()).hexdigest()
        ):
            raise ValueError("Audit input, result, and local model identity must agree")
        return self


def _error(code: str, message: str, exit_code: int, **details) -> int:
    print(
        json.dumps({"processing_status": "failed", "error": code, "message": message, **details}),
        file=sys.stderr,
    )
    return exit_code


def _prepare_paths(paths: list[Path], protected: tuple[Path, ...]) -> list[Path]:
    resolved = [p.expanduser().resolve() for p in paths]
    if len(set(resolved)) != len(resolved) or set(resolved) & {
        p.expanduser().resolve() for p in protected
    }:
        raise ValueError("Export destinations conflict")
    for original, path in zip(paths, resolved, strict=True):
        if path.exists() or original.expanduser().is_symlink():
            raise FileExistsError("Existing files are never overwritten")
        path.parent.mkdir(parents=True, exist_ok=True)
        # Discover unwritable destinations before spending time on inference.
        with tempfile.TemporaryFile(dir=path.parent):
            pass
    return resolved


def _publish_exports(exports: list[tuple[Path, str]]) -> None:
    """Stage complete files, publish without replacement, roll back owned files on error."""
    staged = []
    published = []
    try:
        for destination, data in exports:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=destination.parent,
                prefix=".claim-triage-",
                suffix=".tmp",
                delete=False,
            ) as stream:
                staged.append((Path(stream.name), destination))
                stream.write(data + "\n")
        for temporary, destination in staged:
            os.link(temporary, destination)  # Atomic exclusive publication; never replace a file.
            published.append(destination)
    except BaseException:
        for destination in published:
            destination.unlink(missing_ok=True)
        raise
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)


async def _execute(claim, settings):
    try:
        runtime = await inspect_local_runtime(settings)
    except LocalRuntimeError as exc:
        if str(exc) != "local_runtime_unavailable":
            raise
        runtime = None
        result = degraded_claim(claim, settings, "local_runtime_unavailable")
    else:
        result = await triage_claim(claim, settings)
    return CliRunArtifact(artifact_version="2.0.0", claim=claim, local_runtime=runtime, run=result)


def run_triage(args) -> int:
    try:
        with args.case.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            return _error("input_too_large", "Claim JSON must not exceed 1 MiB.", 2)
        claim = ClaimInput.model_validate_json(raw)
    except OSError:
        return _error("input_unreadable", "Claim JSON could not be read.", 2)
    except ValidationError:
        return _error(
            "invalid_claim", "Run validate-claim on this file to inspect field errors.", 2
        )

    try:
        overrides = {}
        if args.repeated_claims_threshold is not None:
            overrides["repeated_claims_threshold"] = args.repeated_claims_threshold
        settings = Settings(_env_file=args.env_file, **overrides)
    except (ValueError, OSError):
        return _error(
            "invalid_configuration", "Check the selected environment file and settings.", 2
        )
    if settings.llm_provider != "ollama":
        return _error("local_provider_required", "Set LLM_PROVIDER=ollama for this command.", 2)
    if settings.missing_api_settings():
        return _error("missing_model", "Set MODEL_NAME=qwen3:8b in the local environment file.", 2)

    paths = [p for p in (args.output, args.audit_output) if p is not None]
    try:
        destinations = _prepare_paths(paths, (args.case, args.env_file))
    except (OSError, ValueError):
        return _error(
            "export_destination_invalid", "Choose distinct, writable, new export files.", 4
        )

    try:
        artifact = asyncio.run(_execute(claim, settings))
    except LocalRuntimeError as exc:
        message = (
            "Download the configured model with Ollama before running triage."
            if str(exc) == "local_model_not_found"
            else "Check the local server; start it with sh scripts/start_ollama.sh."
        )
        return _error(str(exc), message, 3)
    except LLMIntegrationError as exc:
        return _error(
            exc.code,
            "The local model did not produce a validated result. Retry or review manually.",
            3,
            stage=exc.stage,
            provider_requests=len(exc.calls),
        )
    except (ConfigurationError, PolicyRegistryError):
        return _error("invalid_configuration", "Check provider settings and policy resources.", 2)
    except KeyboardInterrupt:
        return _error("interrupted", "Local triage was interrupted; no result was exported.", 130)
    except Exception:
        # Last CLI boundary: never echo unknown exceptions containing settings or claim data.
        return _error(
            "unexpected_local_failure",
            "Local triage failed before a validated result was available.",
            3,
        )

    result = artifact.run.output
    exports = []
    paths_iter = iter(destinations)
    if args.output is not None:
        exports.append((next(paths_iter), result.model_dump_json(indent=2)))
    if args.audit_output is not None:
        exports.append((next(paths_iter), artifact.model_dump_json(indent=2)))
    try:
        _publish_exports(exports)
    except KeyboardInterrupt:
        return _error(
            "interrupted", "Export was interrupted; check the selected destinations.", 130
        )
    except OSError:
        return _error(
            "export_failed",
            "Assessment produced, but export failed; check the selected destinations.",
            4,
            model_completed=result.metadata.processing_status == "completed",
        )

    if args.format == "json":
        print(result.model_dump_json(indent=2))
    else:
        if result.metadata.processing_status == "degraded":
            print(
                "DEGRADED RESULT: deterministic fallback, Low confidence; manual review required.\n"
            )
        print("Preliminary claim triage. A human claim officer makes the final decision.\n")
        print(
            "Scope: narrative conflict and inconsistent-story detection is deferred to "
            "the officer; concrete input consistency checks remain active.\n"
        )
        print(render_required_fields(result))
        print(
            f"\nConfidence Score:\n{result.confidence_score}"
            f"\n\nConfidence Rationale:\n{result.confidence_rationale}"
        )
        if result.remarks:
            print("\nRemarks:\n" + "\n".join(f"- {remark}" for remark in result.remarks))
        print(
            f"\nRun ID: {result.metadata.run_id}\nProvider: ollama / {result.metadata.model_name}"
        )
    if result.metadata.processing_status == "degraded":
        print(
            json.dumps(
                {
                    "processing_status": "degraded",
                    "fallback_reason": result.metadata.fallback_reason,
                }
            ),
            file=sys.stderr,
        )
        return 5
    return 0
