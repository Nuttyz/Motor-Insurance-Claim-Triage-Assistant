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
    version = f"{stage}_v3"
    if stage == "explain":
        version = "explain_v8"
    elif provider == "ollama":
        version = f"{stage}_ollama_v8"
    raw = (
        files("claim_triage")
        .joinpath("resources", "prompts", version + ".md")
        .read_text(encoding="utf-8")
    )
    return Prompt(
        version=version,
        sha256=hashlib.sha256(raw.encode()).hexdigest(),
        instructions="TRUSTED POLICY AND AGREED INTERPRETATIONS (reference, not incident facts)\n"
        + "\n".join(
            line
            for line in registry.grounding_context(repeated_claims_threshold=threshold).splitlines()
            if not line.startswith("INTERPRETATION CONFIGURATION:")
        )
        + "\n\nTASK INSTRUCTIONS\n"
        + raw,
    )


def narrative_context(claim: ClaimInput) -> dict:
    """Do not expose structured defaults for the interpreter to copy as narrative facts."""
    return {
        "claim_description": claim.claim_description,
        "documents_submitted": [
            {"description": document.description} for document in claim.documents_submitted
        ]
        if claim.documents_submitted is not None
        else None,
    }
