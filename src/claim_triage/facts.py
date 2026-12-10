"""Evidence-linked narrative observations, produced by the later interpretation layer."""

from typing import Literal, Self

from pydantic import Field, StrictBool, model_validator

from claim_triage.schemas import (
    ClaimInput,
    Contract,
    EventType,
    EvidenceReference,
    Identifier,
    resolve_pointer,
)

FactName = Literal[
    "intoxicated_driving",
    "illegal_racing",
    "intentional_damage",
    "outside_permitted_geography",
    "third_party_involved",
    "severe_damage",
    "suspicious_pattern",
    "material_story_inconsistency",
    "conflicting_information",
]

# Retain legacy contract names for saved audits, but do not automate these judgments
# until insurer-approved criteria and independently reviewed examples exist.
DEFERRED_NARRATIVE_OBSERVATIONS = frozenset(
    {"material_story_inconsistency", "conflicting_information"}
)


class FactObservation(Contract):
    name: FactName
    value: StrictBool | None
    evidence: tuple[EvidenceReference, ...] = Field(min_length=1, max_length=20)


class ClaimFacts(Contract):
    """Only asserted observations; an omitted fact is not a verified negative."""

    claim_id: Identifier
    interpretation_source: Literal["manual_test", "llm"]
    event_type: EventType | None = None
    event_evidence: tuple[EvidenceReference, ...] = Field(default=(), max_length=20)
    observations: tuple[FactObservation, ...] = Field(default=(), max_length=9)

    @model_validator(mode="after")
    def validate_observations(self) -> Self:
        names = [item.name for item in self.observations]
        if len(names) != len(set(names)):
            raise ValueError("Fact observation names must be unique")
        if (self.event_type is None) != (not self.event_evidence):
            raise ValueError("An extracted event needs evidence and vice versa")
        return self


def validate_facts(claim: ClaimInput, facts: ClaimFacts) -> None:
    """Check source existence/quotes, not semantic entailment or incident truth."""
    if claim.claim_id != facts.claim_id:
        raise ValueError("Narrative observations belong to another claim")
    payload = claim.model_dump(mode="json")
    refs = list(facts.event_evidence)
    refs.extend(ref for item in facts.observations for ref in item.evidence)
    for ref in refs:
        if ref.source_pointer.startswith("/provenance"):
            raise ValueError("Facts must cite claim data, not provenance notes")
        value = resolve_pointer(payload, ref.source_pointer)
        if ref.quote is not None:
            if not isinstance(value, str):
                raise ValueError("Quoted fact evidence must cite text")
            if ref.start is not None:
                if ref.end > len(value) or value[ref.start : ref.end] != ref.quote:
                    raise ValueError("Fact quote does not match its exact source span")
            elif ref.quote not in value:
                raise ValueError("Fact quote is absent from its cited field")
