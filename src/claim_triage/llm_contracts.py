"""Provider-facing drafts exclude application-owned decisions and audit metadata."""

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from claim_triage.facts import FactObservation
from claim_triage.schemas import (
    Confidence,
    Contract,
    EventType,
    EvidenceReference,
    ShortText,
    Text,
)


class InterpretationDraft(Contract):
    event_type: EventType | None
    event_evidence: tuple[EvidenceReference, ...] = Field(max_length=20)
    observations: tuple[FactObservation, ...] = Field(max_length=9)


class WritingDraft(Contract):
    """AI prose/confidence only; the application owns evidence selection and decisions."""

    claim_summary: ShortText
    reasoning: Text
    confidence_level: Confidence
    confidence_score: Annotated[int, Field(ge=1, le=3, strict=True)]
    confidence_rationale: ShortText

    @model_validator(mode="after")
    def matching_confidence(self) -> Self:
        if self.confidence_score != {"High": 3, "Medium": 2, "Low": 1}[self.confidence_level]:
            raise ValueError("Confidence label and score disagree")
        return self


class LocalEvidence(Contract):
    source_pointer: str
    quote: str | None


class LocalObservation(Contract):
    value: Literal["present", "explicitly_denied", "unresolved"]
    evidence: tuple[LocalEvidence, ...] = Field(min_length=1, max_length=3)


class LocalObservations(Contract):
    """Fixed slots prevent duplicate indicators before the common validation boundary."""

    intoxicated_driving: LocalObservation | None
    illegal_racing: LocalObservation | None
    intentional_damage: LocalObservation | None
    outside_permitted_geography: LocalObservation | None
    third_party_involved: LocalObservation | None
    severe_damage: LocalObservation | None
    suspicious_pattern: LocalObservation | None
    material_story_inconsistency: LocalObservation | None
    conflicting_information: LocalObservation | None


class LocalEvent(Contract):
    event_type: EventType
    evidence: tuple[LocalEvidence, ...] = Field(min_length=1, max_length=3)


class LocalInterpretationDraft(Contract):
    event: LocalEvent | None
    observations: LocalObservations

    def common_draft(self) -> InterpretationDraft:
        return InterpretationDraft(
            event_type=self.event.event_type if self.event else None,
            event_evidence=[e.model_dump() for e in self.event.evidence] if self.event else [],
            observations=[
                {
                    "name": name,
                    **observation.model_dump(),
                    "value": {"present": True, "explicitly_denied": False, "unresolved": None}[
                        observation.value
                    ],
                }
                for name in LocalObservations.model_fields
                if (observation := getattr(self.observations, name)) is not None
            ],
        )


class LocalWritingDraft(Contract):
    """The AI assesses a label; Python applies the agreed ordinal score mapping."""

    claim_summary: ShortText
    explanation: Text
    confidence_level: Confidence
    confidence_rationale: ShortText

    def common_draft(self, route: str) -> WritingDraft:
        return WritingDraft(
            **self.model_dump(exclude={"explanation"}),
            reasoning=f"{route}. {self.explanation}",
            confidence_score={"High": 3, "Medium": 2, "Low": 1}[self.confidence_level],
        )
