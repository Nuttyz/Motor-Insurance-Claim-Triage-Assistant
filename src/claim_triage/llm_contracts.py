"""Provider-facing drafts exclude application-owned decisions and audit metadata."""

from typing import Annotated, Literal, Self

from pydantic import Field, StrictBool, model_validator

from claim_triage.facts import FactObservation
from claim_triage.schemas import (
    AssessmentReference,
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
    value: StrictBool | Literal["unresolved"]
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


class LocalInterpretationDraft(Contract):
    event_type: EventType | None
    event_evidence: tuple[LocalEvidence, ...] = Field(max_length=3)
    observations: LocalObservations

    def common_draft(self) -> InterpretationDraft:
        return InterpretationDraft(
            event_type=self.event_type,
            event_evidence=[e.model_dump() for e in self.event_evidence],
            observations=[
                {
                    "name": name,
                    **observation.model_dump(),
                    "value": None if observation.value == "unresolved" else observation.value,
                }
                for name in LocalObservations.model_fields
                if (observation := getattr(self.observations, name)) is not None
            ],
        )


class ExplanationReference(AssessmentReference):
    output_pointer: Literal["/claim_summary", "/reasoning", "/confidence_rationale"]
    evidence: tuple[EvidenceReference, ...] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def require_policy_reference(self) -> Self:
        if not self.source_rule_ids and not self.interpretation_ids:
            raise ValueError("Explanation references must identify policy or interpretation")
        return self


class ExplanationDraft(Contract):
    claim_summary: ShortText
    reasoning: Text
    confidence_level: Confidence
    confidence_score: Annotated[int, Field(ge=1, le=3, strict=True)]
    confidence_rationale: ShortText
    references: tuple[ExplanationReference, ...] = Field(min_length=3, max_length=30)

    @model_validator(mode="after")
    def validate_confidence_and_references(self) -> Self:
        if self.confidence_score != {"High": 3, "Medium": 2, "Low": 1}[self.confidence_level]:
            raise ValueError("Confidence label and score disagree")
        if {r.output_pointer for r in self.references} != {
            "/claim_summary",
            "/reasoning",
            "/confidence_rationale",
        }:
            raise ValueError("Each generated explanation field needs its own references")
        return self


class LocalReference(Contract):
    source_rule_ids: tuple[str, ...] = Field(max_length=3)
    interpretation_ids: tuple[str, ...] = Field(max_length=2)
    evidence: tuple[LocalEvidence, ...] = Field(min_length=1, max_length=3)


class LocalReasoningReference(LocalReference):
    pass


class LocalExplanationReferences(Contract):
    claim_summary: LocalReference
    reasoning: LocalReasoningReference
    confidence_rationale: LocalReference


class LocalExplanationDraft(Contract):
    claim_summary: ShortText
    reasoning: Text
    confidence_level: Confidence
    confidence_score: Annotated[int, Field(ge=1, le=3, strict=True)]
    confidence_rationale: ShortText
    references: LocalExplanationReferences

    def common_draft(self) -> ExplanationDraft:
        data = self.model_dump(exclude={"references"})
        return ExplanationDraft(
            **data,
            references=[
                {"output_pointer": "/" + name, **getattr(self.references, name).model_dump()}
                for name in LocalExplanationReferences.model_fields
            ],
        )
