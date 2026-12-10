"""Frozen repeated evaluation. --live explicitly permits local Ollama generation only."""

import argparse
import asyncio
import hashlib
import json
import math
import statistics
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from suite import ROOT, catalog, evaluator_hashes, score, source_hashes

from claim_triage.config import Settings
from claim_triage.local_runtime import LocalRuntimeError, inspect_local_runtime
from claim_triage.ollama_provider import OllamaProvider
from claim_triage.provider import ConfigurationError
from claim_triage.service import LLMIntegrationError, triage_claim


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2) + "\n")


async def recorded_run(claim, config, path):
    """Parsed synthetic drafts aid diagnosis; rejected drafts are never final assessments."""
    provider = OllamaProvider(config)
    generate = provider.generate
    drafts = []

    async def capture(**kwargs):
        entry = {"type": kwargs["response_model"].__name__, "parsed_value": None}
        drafts.append(entry)
        reply = await generate(**kwargs)
        entry["parsed_value"] = reply.value.model_dump(mode="json")
        return reply

    provider.generate = capture
    try:
        return await triage_claim(claim, config, provider=provider)
    finally:
        await provider.aclose()
        save(
            path,
            {
                "catalog_synthetic_data_only": True,
                "may_include_rejected_drafts": True,
                "note": "Diagnostic drafts, not final output. Check call acceptance.",
                "drafts": drafts,
            },
        )


def aggregate(rows):
    usable = [r for r in rows if "score" in r]
    times = [r["latency_ms"] / 1000 for r in usable]
    per_case = {}
    for name in dict.fromkeys(r["case_id"] for r in rows):
        items = [r for r in usable if r["case_id"] == name]
        per_case[name] = {
            "runs": len(items),
            "completed": sum(r["score"]["completed"] for r in items),
            "core_pass": sum(r["score"]["core_pass"] for r in items),
            "extraction_match": sum(r["score"]["extraction_exact_match"] for r in items),
            "targeted_pass": sum(r["score"]["targeted_pass"] for r in items),
            "routes": sorted({r["route"] for r in items}),
            "route_stable": len(items) > 1 and len({r["route"] for r in items}) == 1,
            "statuses": [r["processing_status"] for r in items],
        }
    return {
        "recorded_runs": len(rows),
        "completed": sum(r["score"]["completed"] for r in usable),
        "degraded": sum(r["processing_status"] == "degraded" for r in usable),
        "hard_errors": len(rows) - len(usable),
        "core_pass": sum(r["score"]["core_pass"] for r in usable),
        "extraction_match": sum(r["score"]["extraction_exact_match"] for r in usable),
        "targeted_pass": sum(r["score"]["targeted_pass"] for r in usable),
        "generation_requests": sum(r.get("generation_requests", 0) for r in rows),
        "correction_attempts": sum(r.get("corrections", 0) for r in rows),
        "usage_known_runs": sum(r.get("usage") is not None for r in usable),
        "known_token_subtotal": sum(r["usage"]["total_tokens"] for r in usable if r.get("usage")),
        "latency_seconds_median": statistics.median(times) if times else None,
        "latency_seconds_p95_nearest_rank": sorted(times)[math.ceil(0.95 * len(times)) - 1]
        if times
        else None,
        "latency_seconds_max": max(times) if times else None,
        "cohorts": {
            cohort: {
                "runs": len([r for r in rows if r["cohort"] == cohort]),
                "completed": sum(
                    r.get("score", {}).get("completed", False)
                    for r in rows
                    if r["cohort"] == cohort
                ),
                "core_pass": sum(
                    r.get("score", {}).get("core_pass", False)
                    for r in rows
                    if r["cohort"] == cohort
                ),
                "targeted_pass": sum(
                    r.get("score", {}).get("targeted_pass", False)
                    for r in rows
                    if r["cohort"] == cohort
                ),
            }
            for cohort in dict.fromkeys(r["cohort"] for r in rows)
        },
        "per_case": per_case,
    }


async def evaluate(args, settings, cases):
    # Inventory establishes identity before generation; never substitute providers/models.
    runtime = await inspect_local_runtime(settings)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = args.output_dir / f"{args.label}_{stamp}_{uuid4().hex[:8]}"
    destination.mkdir(parents=True, exist_ok=False)
    hashes = source_hashes()
    scoring_hashes = evaluator_hashes()
    rows, state = [], "completed"
    jobs = [
        (repeat, c)
        for repeat in range(1, args.repeats + 1)
        for c in cases
        if c.cohort == "core" or repeat == 1
    ]
    print(json.dumps({"started": str(destination), "scheduled_runs": len(jobs)}), flush=True)
    for repeat, case in jobs:
        if source_hashes() != hashes or evaluator_hashes() != scoring_hashes:
            state = "aborted_source_changed"
            break
        config = settings.model_copy(update={"repeated_claims_threshold": case.threshold})
        stem = f"{case.id}_repeat_{repeat}"
        row = {
            "case_id": case.id,
            "cohort": case.cohort,
            "repeat": repeat,
            "threshold": case.threshold,
            "canonical_input_sha256": hashlib.sha256(
                case.claim.model_dump_json().encode()
            ).hexdigest(),
        }
        save(destination / f"{stem}.input.json", case.claim.model_dump(mode="json"))
        try:
            run = await recorded_run(case.claim, config, destination / f"{stem}.drafts.json")
        except LLMIntegrationError as exc:
            row.update(
                processing_status="hard_error",
                error=exc.code,
                generation_requests=sum(c.request_attempted is True for c in exc.calls),
            )
            save(
                destination / f"{stem}.error.json",
                {**row, "calls": [c.model_dump(mode="json") for c in exc.calls]},
            )
            state = "aborted_hard_error"
        except (KeyboardInterrupt, asyncio.CancelledError):
            state = "interrupted"
            break
        else:
            row.update(
                score=score(case, run),
                processing_status=run.output.metadata.processing_status,
                route=run.output.recommended_routing,
                confidence=run.output.confidence_level,
                run_id=str(run.output.metadata.run_id),
                latency_ms=run.output.metadata.latency_ms,
                generation_requests=run.output.metadata.provider_requests,
                usage=run.output.metadata.usage.model_dump() if run.output.metadata.usage else None,
                corrections=sum(c.kind == "correction" for c in run.calls),
                issues=[list(c.validation_issues) for c in run.calls if c.validation_issues],
                run_file=f"{stem}.run.json",
                input_file=f"{stem}.input.json",
                drafts_file=f"{stem}.drafts.json",
            )
            save(destination / row["run_file"], run.model_dump(mode="json"))
        rows.append(row)
        save(destination / f"{stem}.check.json", row)
        print(
            json.dumps(
                {
                    "case": case.id,
                    "repeat": repeat,
                    "status": row["processing_status"],
                    "core_pass": row.get("score", {}).get("core_pass"),
                    "extraction": row.get("score", {}).get("extraction_exact_match"),
                    "targeted_pass": row.get("score", {}).get("targeted_pass"),
                }
            ),
            flush=True,
        )
        if state != "completed":
            break
    try:
        final_runtime = await inspect_local_runtime(settings)
        if final_runtime != runtime:
            state = "model_inventory_changed"
    except LocalRuntimeError:
        state = "runtime_verification_failed"
    report = {
        "artifact_kind": "repeated_local_evaluation",
        "actual_inference": True,
        "created_at": datetime.now(UTC).isoformat(),
        "label": args.label,
        "suite": args.suite,
        "repeats_core": args.repeats,
        "processing_status": state,
        "scheduled_runs": len(jobs),
        "model": runtime.model_dump(mode="json"),
        "source_sha256": hashes,
        "evaluator_sha256": scoring_hashes,
        "settings": settings.model_dump(mode="json", exclude={"openai_api_key"}),
        "cases": [
            {
                "id": c.id,
                "threshold": c.threshold,
                "target": c.target,
                "event": c.event,
                "observations": c.observations,
            }
            for c in cases
        ],
        "rows": rows,
        "aggregate": aggregate(rows),
        "limitations": [
            "Small synthetic development suite, not production accuracy or calibration.",
            "Temperature-zero repeats are not independent random samples.",
            "Targeted checks do not prove every sentence; review prose separately.",
            "Degraded results are not completed AI successes. Unknown usage is not zero.",
            "Local inference only; no API token price or hardware/electricity estimate.",
        ],
    }
    save(destination / "report.json", report)
    print(
        json.dumps({"report": str(destination / "report.json"), "aggregate": report["aggregate"]}),
        flush=True,
    )
    if state != "completed":
        return 2
    return 0 if all(r.get("score", {}).get("targeted_pass", False) for r in rows) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--suite", choices=["core", "all"], default="core")
    parser.add_argument("--repeats", type=int, choices=range(1, 6), default=3)
    parser.add_argument(
        "--label", choices=["baseline", "final", "development"], default="development"
    )
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/evaluation")
    args = parser.parse_args()
    try:
        cases = catalog(args.suite == "all")
        if args.only:
            if not set(args.only) <= {c.id for c in cases}:
                raise ValueError("Unknown evaluation ID")
            cases = [c for c in cases if c.id in args.only]
        if not args.live:
            print(json.dumps({"catalog_valid": True, "cases": len(cases), "model_requests": 0}))
            return 0
        settings = Settings(_env_file=ROOT / ".env")
        if settings.llm_provider != "ollama" or settings.missing_api_settings():
            raise ConfigurationError("Local model configuration is required")
        return asyncio.run(evaluate(args, settings, cases))
    except (ValueError, OSError, ConfigurationError, LocalRuntimeError):
        print(
            json.dumps({"evaluation_status": "failed", "error": "input_configuration_or_runtime"})
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
