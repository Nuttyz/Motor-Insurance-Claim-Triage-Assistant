"""Local model-assisted triage and offline setup/policy diagnostics."""

import argparse
import json
import platform
from pathlib import Path

from pydantic import ValidationError

from claim_triage import __version__
from claim_triage.config import EXCLUDE_CURRENT_CLAIM, HISTORY_WINDOW_MONTHS, Settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Motor claim triage prototype")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check-setup", help="Validate local setup without API requests")
    check.add_argument(
        "--require-api-config",
        action="store_true",
        help="Require selected-provider configuration; Ollama needs no key (no request)",
    )
    commands.add_parser("check-policy", help="Validate policy and show effective configuration")
    schema = commands.add_parser("show-schema", help="Print an application JSON Schema, offline")
    schema.add_argument("contract", choices=["input", "assessment", "output"])
    validate = commands.add_parser("validate-claim", help="Validate claim JSON without triaging it")
    validate.add_argument("path", type=Path)
    scenarios = commands.add_parser(
        "check-scenarios", help="Validate synthetic input/expectation artifacts, offline"
    )
    scenarios.add_argument("--cases-dir", type=Path, default=Path("data/cases"))
    scenarios.add_argument(
        "--expectations", type=Path, default=Path("evaluation/expectations.json")
    )
    rules = commands.add_parser("check-rules", help="Run deterministic policy checks; no AI call")
    rules.add_argument("path", type=Path)
    rules.add_argument("--facts", type=Path, help="Evidence-linked narrative observations JSON")
    triage = commands.add_parser("triage", help="Triage one claim with local Ollama inference")
    triage.add_argument(
        "--case", type=Path, required=True, help="ClaimInput JSON file, up to 1 MiB"
    )
    triage.add_argument(
        "--env-file", type=Path, default=Path(".env"), help="Settings file (default: .env in cwd)"
    )
    triage.add_argument("--format", choices=["text", "json"], default="text", help="Stdout format")
    triage.add_argument("--output", type=Path, help="Save TriageOutput JSON to a new file")
    triage.add_argument(
        "--audit-output", type=Path, help="Save input, full run, and model identity to a new file"
    )
    triage.add_argument(
        "--repeated-claims-threshold",
        type=int,
        help="Override the prior-claims trigger for this run",
    )
    args = parser.parse_args(argv)

    if args.command == "triage":
        from claim_triage.triage_cli import run_triage

        return run_triage(args)

    if args.command == "check-scenarios":
        from claim_triage.evaluation_cases import load_scenario_catalog
        from claim_triage.policy import load_policy

        try:
            claims, expectations = load_scenario_catalog(
                args.cases_dir, args.expectations, load_policy()
            )
        except (OSError, ValueError):
            print(json.dumps({"scenarios_valid": False, "error": "Scenario validation failed"}))
            return 2
        print(
            json.dumps(
                {
                    "scenarios_valid": True,
                    "case_count": len(claims),
                    "expectation_kind": expectations.artifact_kind,
                    "claim_evaluation_performed": False,
                    "api_requests_made": 0,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "show-schema":
        from claim_triage.schemas import contract_json_schema

        print(json.dumps(contract_json_schema(args.contract), indent=2))
        return 0

    if args.command == "validate-claim":
        from claim_triage.schemas import ClaimInput

        try:
            with args.path.open("rb") as stream:
                raw = stream.read(1_048_577)
            if len(raw) > 1_048_576:
                print(json.dumps({"claim_valid": False, "error": "Claim JSON exceeds 1 MiB"}))
                return 2
            ClaimInput.model_validate_json(raw)
        except OSError:
            print(json.dumps({"claim_valid": False, "error": "Claim JSON could not be read"}))
            return 2
        except ValidationError as exc:
            print(json.dumps({"claim_valid": False, "errors": _safe_errors(exc)}, indent=2))
            return 2
        print(json.dumps({"claim_valid": True, "claim_evaluation_performed": False}))
        return 0

    try:
        settings = Settings()
    except ValidationError as exc:
        # Validation errors can contain an entire settings input, including a key.
        # Only report field locations and error codes, never raw inputs/context.
        errors = _safe_errors(exc)
        print(json.dumps({"local_setup_valid": False, "configuration_errors": errors}, indent=2))
        return 2

    if args.command == "check-rules":
        from claim_triage.facts import ClaimFacts
        from claim_triage.fixtures import load_claim_case
        from claim_triage.policy import load_policy
        from claim_triage.rules import evaluate_claim

        try:
            claim = load_claim_case(args.path)
            facts = ClaimFacts.model_validate_json(args.facts.read_text()) if args.facts else None
            registry = load_policy()
            result = evaluate_claim(
                claim,
                facts=facts,
                registry=registry,
                effective_policy=registry.effective(
                    repeated_claims_threshold=settings.repeated_claims_threshold
                ),
            )
        except (OSError, ValueError):
            print(
                json.dumps({"policy_checks_valid": False, "error": "Claim/fact validation failed"})
            )
            return 2
        print(result.model_dump_json(indent=2))
        return 0

    if args.command == "check-policy":
        from claim_triage.policy import PolicyRegistryError, load_policy

        try:
            registry = load_policy()
            effective = registry.effective(
                repeated_claims_threshold=settings.repeated_claims_threshold
            )
        except PolicyRegistryError:
            print(json.dumps({"policy_valid": False, "error": "Policy registry validation failed"}))
            return 2
        print(
            json.dumps(
                {
                    "policy_valid": True,
                    "source_rule_count": len(registry.source_rules),
                    "interpretation_count": len(registry.interpretations),
                    "effective_policy": effective.model_dump(mode="json"),
                    "effective_fingerprint": effective.fingerprint,
                    "policy_checks_implemented": True,
                    "ai_triage_implemented": True,
                },
                indent=2,
            )
        )
        return 0

    missing = settings.missing_api_settings()
    print(
        json.dumps(
            {
                "version": __version__,
                "python_version": platform.python_version(),
                "local_setup_valid": True,
                "provider": settings.llm_provider,
                "api_configuration_complete": not missing,
                "missing_api_settings": missing,
                "api_access_verified": False,
                "api_requests_made": 0,
                "repeated_claims_threshold": settings.repeated_claims_threshold,
                "history_window_months": HISTORY_WINDOW_MONTHS,
                "exclude_current_claim": EXCLUDE_CURRENT_CLAIM,
                "llm_integration_implemented": True,
                "triage_cli_implemented": True,
                "policy_checks_implemented": True,
            },
            indent=2,
        )
    )
    return 2 if args.require_api_config and missing else 0


def _safe_errors(exc: ValidationError) -> list[dict]:
    return [
        {"field": ".".join(map(str, e["loc"])) or "input", "type": e["type"]}
        for e in exc.errors(include_input=False, include_context=False, include_url=False)
    ]


if __name__ == "__main__":
    raise SystemExit(main())
