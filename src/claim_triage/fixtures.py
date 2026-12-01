"""Input-only scenario loading. Never load evaluation answers into runtime claims."""

from pathlib import Path

from claim_triage.schemas import ClaimInput


def load_claim_case(path: Path) -> ClaimInput:
    return ClaimInput.model_validate_json(path.read_text(encoding="utf-8"))


def load_claim_cases(directory: Path) -> tuple[ClaimInput, ...]:
    paths = sorted(directory.glob("case_*.json"))
    if not paths:
        raise ValueError("No claim-case inputs were found")
    claims = tuple(load_claim_case(path) for path in paths)
    if len({claim.claim_id for claim in claims}) != len(claims):
        raise ValueError("Scenario claim identifiers must be unique")
    return claims
