"""Application data contracts. Validation does not perform claim triage."""

import re
from datetime import date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from claim_triage.policy import EffectivePolicy, PolicyRegistry, Route

CONTRACT_VERSION = "1.0.0"
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
Text = Annotated[str, StringConstraints(min_length=1, max_length=20000, pattern=r"\S")]
ShortText = Annotated[str, StringConstraints(min_length=1, max_length=1000, pattern=r"\S")]
Count = Annotated[int, Field(ge=0, strict=True)]
PositiveCount = Annotated[int, Field(gt=0, strict=True)]
Pointer = Annotated[str, StringConstraints(pattern=r"^/", max_length=1024)]
Fingerprint = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
DocumentType = Literal[
    "claim_form",
    "driving_license",
    "vehicle_registration",
    "damage_photos",
    "incident_report",
    "police_report",
    "third_party_contact",
    "damage_evidence",
    "other",
]
DOCUMENT_LABEL_ALIASES = {
    "claim form": "claim_form",
    "driving license": "driving_license",
    "driver's license": "driving_license",
    "drivers license": "driving_license",
    "copy of driving license": "driving_license",
    "vehicle registration": "vehicle_registration",
    "photos of damage": "damage_photos",
    "damage photos": "damage_photos",
    "incident report": "incident_report",
    "police report": "police_report",
    "third-party contact information": "third_party_contact",
    "damage evidence": "damage_evidence",
}
EvidenceSubject = Literal["customer_vehicle", "third_party_vehicle", "both_vehicles", "unknown"]
EventType = Literal["collision", "theft", "fire", "flood", "third_party_property_damage", "other"]
Coverage = Literal["Likely covered", "Possibly covered", "Not covered", "Cannot determine"]
Confidence = Literal["High", "Medium", "Low"]
OUTPUT_HEADINGS = (
    ("claim_summary", "Claim Summary"),
    ("initial_coverage_assessment", "Initial Coverage Assessment"),
    ("missing_information", "Missing Information"),
    ("risk_flags", "Risk Flags"),
    ("recommended_routing", "Recommended Routing"),
    ("reasoning", "Reasoning"),
    ("confidence_level", "Confidence Level"),
)


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class DocumentEvidence(Contract):
    document_id: Identifier
    document_type: DocumentType
    original_label: ShortText | None = None
    status: Literal["submitted", "missing", "unknown"] = "submitted"
    quality: Literal["adequate", "unclear", "not_assessed"] = "not_assessed"
    subject: EvidenceSubject = "unknown"
    description: Text | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_label(cls, value):
        if isinstance(value, dict) and isinstance(value.get("document_type"), str):
            label = value["document_type"]
            normalized = DOCUMENT_LABEL_ALIASES.get(" ".join(label.casefold().split()))
            if normalized is not None:
                return {
                    **value,
                    "document_type": normalized,
                    "original_label": (
                        label if value.get("original_label") is None else value["original_label"]
                    ),
                }
        return value

    @model_validator(mode="after")
    def validate_quality(self) -> Self:
        if self.status != "submitted" and self.quality != "not_assessed":
            raise ValueError("Unsubmitted or unknown evidence cannot have assessed quality")
        return self


def _calendar_date(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        raise ValueError("Use a calendar date, not a timestamp")
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    raise ValueError("Use an ISO YYYY-MM-DD calendar date or null")


class ClaimRecord(Contract):
    """Raw history can include the current claim; the rule engine must exclude it."""

    claim_id: Identifier
    submitted_date: date | None = None
    _date = field_validator("submitted_date", mode="before")(_calendar_date)


class ClaimHistory(Contract):
    """A summary count is explicitly PRIOR claims; an unknown scope stays unknown."""

    prior_claim_count: Count | None = None
    observation_window_months: PositiveCount | None = None
    as_of_date: date | None = None
    claim_records: tuple[ClaimRecord, ...] | None = Field(default=None, max_length=500)
    records_completeness: Literal["complete", "partial", "unknown"] = "unknown"
    notes: Text | None = None
    _date = field_validator("as_of_date", mode="before")(_calendar_date)

    @model_validator(mode="after")
    def validate_records(self) -> Self:
        if self.claim_records is None and self.records_completeness != "unknown":
            raise ValueError("A completeness assertion requires a record inventory")
        if self.claim_records is not None:
            ids = [r.claim_id for r in self.claim_records]
            if len(ids) != len(set(ids)):
                raise ValueError("History claim identifiers must be unique")
        return self


class FieldProvenance(Contract):
    field_pointer: Pointer
    origin: Literal[
        "source_provided",
        "mocked_background",
        "user_confirmed_test_interpretation",
        "user_provided",
    ]
    source_reference: ShortText | None = None
    note: Text | None = None


class ClaimInput(Contract):
    schema_version: Literal["1.0.0"] = CONTRACT_VERSION
    claim_id: Identifier
    customer_id: Identifier | None = None
    vehicle: ShortText | None = None
    incident_date: date | None = None
    claim_submitted_date: date | None = None
    claim_description: Text | None = None
    documents_submitted: tuple[DocumentEvidence, ...] | None = Field(default=None, max_length=100)
    customer_claim_history: ClaimHistory | None = None
    event_type: EventType | None = None
    reported_submission_delay_days: Count | None = None
    late_submission_reason: Text | None = None
    late_reason_validity: Literal["unknown", "valid", "invalid"] = "unknown"
    late_reason_assessment_source: ShortText | None = None
    third_party_involved: StrictBool | None = None
    outside_permitted_geography: StrictBool | None = None
    provenance: tuple[FieldProvenance, ...] = Field(default=(), max_length=300)
    _dates = field_validator("incident_date", "claim_submitted_date", mode="before")(_calendar_date)

    @model_validator(mode="after")
    def validate_input(self) -> Self:
        if (
            self.incident_date is not None
            and self.claim_submitted_date is not None
            and self.claim_submitted_date < self.incident_date
        ):
            raise ValueError("Submission cannot precede the incident date")
        if self.documents_submitted is not None:
            ids = [d.document_id for d in self.documents_submitted]
            if len(ids) != len(set(ids)):
                raise ValueError("Document identifiers must be unique")
        if self.late_reason_validity != "unknown" and self.late_reason_assessment_source is None:
            raise ValueError("Known late-reason validity needs an explicit assessment source")
        payload = self.model_dump(mode="json")
        for item in self.provenance:
            if item.field_pointer.startswith("/provenance"):
                raise ValueError("Provenance must reference claim data, not provenance itself")
            resolve_pointer(payload, item.field_pointer)
        return self


class EvidenceReference(Contract):
    source_pointer: Pointer
    quote: Text | None = None
    start: Count | None = None
    end: Count | None = None

    @model_validator(mode="after")
    def validate_span(self) -> Self:
        if self.start is not None or self.end is not None:
            if (
                self.start is None
                or self.end is None
                or self.quote is None
                or self.end <= self.start
            ):
                raise ValueError("A text span needs a quote and ordered start/end offsets")
        return self


class AssessmentReference(Contract):
    output_pointer: Pointer
    source_rule_ids: tuple[Identifier, ...] = Field(default=(), max_length=21)
    interpretation_ids: tuple[Identifier, ...] = Field(default=(), max_length=12)
    evidence: tuple[EvidenceReference, ...] = Field(default=(), max_length=100)


class TokenUsage(Contract):
    input_tokens: Count | None = None
    output_tokens: Count | None = None
    total_tokens: Count | None = None

    @model_validator(mode="after")
    def validate_total(self) -> Self:
        if (
            self.input_tokens is not None
            and self.output_tokens is not None
            and self.total_tokens is not None
            and self.total_tokens != self.input_tokens + self.output_tokens
        ):
            raise ValueError("Token totals do not match component counts")
        return self


class RunMetadata(Contract):
    """Application-owned audit fields, not fields for an LLM to invent."""

    contract_version: Literal["1.0.0"] = CONTRACT_VERSION
    claim_id: Identifier
    run_id: UUID
    generated_at: AwareDatetime
    policy: EffectivePolicy
    effective_policy_fingerprint: Fingerprint
    processing_status: Literal["completed", "degraded", "replay"]
    generation_mode: Literal["live_llm", "deterministic_fallback", "saved_output_replay"]
    provider: ShortText | None = None
    model_name: ShortText | None = None
    prompt_version: ShortText | None = None
    provider_requests: Count = 0
    latency_ms: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = None
    usage: TokenUsage | None = None
    prior_claims_12m: Count | None = None
    fallback_reason: Text | None = None
    replayed_from_run_id: UUID | None = None
    human_review_required: Literal[True] = True
    references: tuple[AssessmentReference, ...] = Field(default=(), max_length=100)

    @model_validator(mode="after")
    def validate_status(self) -> Self:
        if self.effective_policy_fingerprint != self.policy.fingerprint:
            raise ValueError("Effective policy fingerprint does not match its snapshot")
        expected = {
            "completed": "live_llm",
            "degraded": "deterministic_fallback",
            "replay": "saved_output_replay",
        }
        if self.generation_mode != expected[self.processing_status]:
            raise ValueError("Processing status and generation mode disagree")
        if self.processing_status == "completed" and (
            not all((self.provider, self.model_name, self.prompt_version))
            or self.provider_requests == 0
        ):
            raise ValueError("Completed AI runs require provider/model/prompt and request metadata")
        if self.processing_status == "degraded" and self.fallback_reason is None:
            raise ValueError("Degraded runs require a fallback reason")
        if self.processing_status != "degraded" and self.fallback_reason is not None:
            raise ValueError("Fallback reason belongs only to a degraded run")
        if (self.processing_status == "replay") != (self.replayed_from_run_id is not None):
            raise ValueError("Replay requires an original run identifier")
        return self


class TriageAssessment(Contract):
    """Seven mandatory fields plus confidence detail and nonblocking remarks."""

    claim_summary: ShortText
    initial_coverage_assessment: Coverage
    missing_information: tuple[ShortText, ...] = Field(max_length=100)
    risk_flags: tuple[ShortText, ...] = Field(max_length=100)
    recommended_routing: Route
    reasoning: Text
    confidence_level: Confidence
    confidence_score: Annotated[int, Field(strict=True, ge=1, le=3)]
    confidence_rationale: ShortText
    remarks: tuple[ShortText, ...] = Field(default=(), max_length=100)

    @model_validator(mode="after")
    def validate_confidence(self) -> Self:
        if self.confidence_score != {"High": 3, "Medium": 2, "Low": 1}[self.confidence_level]:
            raise ValueError("Confidence label and score disagree")
        return self


class TriageOutput(TriageAssessment):
    metadata: RunMetadata

    @model_validator(mode="after")
    def validate_degraded_confidence(self) -> Self:
        if self.metadata.processing_status == "degraded" and self.confidence_level != "Low":
            raise ValueError("Degraded generation requires Low confidence")
        return self


def resolve_pointer(document, pointer: str):
    """Resolve an RFC 6901 field pointer; errors never echo customer field values."""
    if not pointer.startswith("/"):
        raise ValueError("A field reference must start with /")
    value = document
    for token in pointer[1:].split("/"):
        if re.search(r"~(?![01])", token):
            raise ValueError("Invalid JSON pointer escape")
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", token):
            if int(token) >= len(value):
                raise ValueError("Field reference index is out of range")
            value = value[int(token)]
        else:
            raise ValueError("Field reference does not resolve")
    return value


def validate_output_context(
    claim: ClaimInput,
    output: TriageOutput,
    registry: PolicyRegistry,
    *,
    effective_policy: EffectivePolicy | None = None,
) -> None:
    """Check identifiers and cited text. Policy application/entailment remain separate."""
    if output.metadata.claim_id != claim.claim_id:
        raise ValueError("Output belongs to a different claim")
    expected = effective_policy or registry.effective()
    if expected != registry.effective(repeated_claims_threshold=expected.repeated_claims_threshold):
        raise ValueError("Expected run policy differs from the supplied registry")
    if output.metadata.policy != expected:
        raise ValueError("Output policy snapshot differs from the supplied registry")
    claim_data = claim.model_dump(mode="json")
    assessment_data = output.model_dump(mode="json", exclude={"metadata"})
    rules = {r.id for r in registry.source_rules}
    interpretations = {i.id for i in registry.interpretations}
    for ref in output.metadata.references:
        resolve_pointer(assessment_data, ref.output_pointer)
        if (
            not set(ref.source_rule_ids) <= rules
            or not set(ref.interpretation_ids) <= interpretations
        ):
            raise ValueError("Unknown policy or interpretation reference")
        for evidence in ref.evidence:
            source = resolve_pointer(claim_data, evidence.source_pointer)
            if evidence.quote is not None:
                if not isinstance(source, str):
                    raise ValueError("Quoted evidence must refer to a text field")
                if evidence.start is not None:
                    if evidence.end > len(source) or source[evidence.start : evidence.end] != (
                        evidence.quote
                    ):
                        raise ValueError("Evidence quote does not match its text span")
                elif evidence.quote not in source:
                    raise ValueError("Evidence quote is absent from the referenced field")


def render_required_fields(assessment: TriageAssessment) -> str:
    """Render the seven required headings in their assignment order."""
    sections = []
    for field, heading in OUTPUT_HEADINGS:
        value = getattr(assessment, field)
        content = "\n".join(f"- {item}" for item in value) if isinstance(value, tuple) else value
        sections.append(f"{heading}:\n{content or 'None identified.'}")
    return "\n\n".join(sections)


def contract_json_schema(name: Literal["input", "assessment", "output"]) -> dict:
    """Export an application schema; cross-field rules also need Pydantic validation."""
    model = {"input": ClaimInput, "assessment": TriageAssessment, "output": TriageOutput}[name]
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **model.model_json_schema(),
    }
