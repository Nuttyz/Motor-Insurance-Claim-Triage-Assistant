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
    """Combine trusted policy context with a versioned stage instruction file.

    The returned instructions are sent separately from untrusted ``CLAIM_DATA``.
    Evaluation targets are never included. The active local interpretation and
    explanation files are selected by ``stage`` and ``provider``.

    Args:
        stage: Narrative interpretation or checked-result explanation.
        registry: Loaded source rules and agreed interpretations.
        threshold: Effective repeated-claims threshold for this run.
        provider: Provider name used to select the interpretation template.

    Returns:
        Prompt version, template hash, and complete trusted instructions.
    """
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
    """Select only narrative text for the interpretation model.

    Structured defaults, dates, history, document status, and provenance stay
    in ``claim`` for Python checks. Document-description indices are preserved
    so extracted evidence can point back to the original input.

    Returns:
        Claim description and indexed document descriptions, or ``None`` for
        an unknown document inventory.
    """
    return {
        "claim_description": claim.claim_description,
        "documents_submitted": [
            {"description": document.description} for document in claim.documents_submitted
        ]
        if claim.documents_submitted is not None
        else None,
    }
