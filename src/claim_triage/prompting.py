"""Load packaged, versioned prompts and keep untrusted data out of instructions."""

import hashlib
from dataclasses import dataclass
from importlib.resources import files
from typing import Literal

from claim_triage.policy import PolicyRegistry
from claim_triage.schemas import ClaimInput


@dataclass(frozen=True)
class Prompt:
    version: str
    sha256: str
    instructions: str


def load_prompt(
    stage: Literal["interpret", "explain"],
    registry: PolicyRegistry,
    threshold: int,
    provider: str = "openai",
) -> Prompt:
    version = f"{stage}_v2"
    if stage == "explain":
        version = "explain_v4"
    elif provider == "ollama":
        version = f"{stage}_ollama_v4"
    raw = (
        files("claim_triage")
        .joinpath("resources", "prompts", version + ".md")
        .read_text(encoding="utf-8")
    )
    return Prompt(
        version=version,
        sha256=hashlib.sha256(raw.encode()).hexdigest(),
        instructions=raw
        + "\n\nTRUSTED POLICY AND AGREED INTERPRETATIONS\n"
        + "\n".join(
            line
            for line in registry.grounding_context(repeated_claims_threshold=threshold).splitlines()
            if not line.startswith("INTERPRETATION CONFIGURATION:")
        ),
    )


def claim_context(claim: ClaimInput) -> dict:
    """IDs and fixture provenance do not help incident interpretation."""
    payload = claim.model_dump(mode="json", exclude={"claim_id", "customer_id", "provenance"})
    for document in payload["documents_submitted"] or ():
        document.pop("document_id", None)
    history = payload["customer_claim_history"]
    if history is not None:
        for record in history["claim_records"] or ():
            record.pop("claim_id", None)
    return payload
