"""Setup diagnostics. Triage and evaluation commands arrive in later milestones."""

import argparse
import json
import platform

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
        help="Exit with status 2 if the API key or model name is missing (no API request)",
    )
    args = parser.parse_args(argv)

    try:
        settings = Settings()
    except ValidationError as exc:
        # Validation errors can contain an entire settings input, including a key.
        # Only report field locations and error codes, never raw inputs/context.
        errors = [
            {"field": ".".join(map(str, e["loc"])) or "settings", "type": e["type"]}
            for e in exc.errors(include_input=False, include_context=False, include_url=False)
        ]
        print(json.dumps({"local_setup_valid": False, "configuration_errors": errors}, indent=2))
        return 2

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
                "triage_implemented": False,
            },
            indent=2,
        )
    )
    return 2 if args.require_api_config and missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
