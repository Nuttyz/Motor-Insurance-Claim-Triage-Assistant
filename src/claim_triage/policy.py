"""Versioned policy data and integrity checks; claim evaluation is a later milestone."""

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

Route = Literal["Standard processing", "Manual review", "Fraud review", "Rejection review"]
EXPECTED_RULE_IDS = frozenset(
    f"{prefix}-{number:02}"
    for prefix, count in [("COV", 5), ("EXC", 5), ("DOC", 7), ("ROUTE", 4)]
    for number in range(1, count + 1)
)
EXPECTED_INTERPRETATION_IDS = frozenset(f"INT-{number:02}" for number in range(1, 13))


class RegistryRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PolicySource(RegistryRecord):
    filename: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    section: str
    pdf_pages: tuple[int, ...]


class SourceContext(RegistryRecord):
    covered_events: str
    exclusions: str
    universal_documents: str
    theft_documents: str
    third_party_documents: str


class SourceRule(RegistryRecord):
    id: str
    category: Literal["covered_event", "exclusion", "document_requirement", "routing"]
    key: str = Field(min_length=1)
    source_text: str = Field(min_length=1)
    pdf_page: Literal[5, 6]
    applies_to: Literal["all_claims", "theft", "third_party_damage"] | None = None


class Interpretation(RegistryRecord):
    id: str = Field(pattern=r"^INT-\d{2}$")
    source_rule_ids: tuple[str, ...] = Field(min_length=1)
    decision: str = Field(min_length=1)
    authority: Literal["user_confirmed_prototype_interpretation"]


class ConfidenceScores(RegistryRecord):
    High: Literal[3]
    Medium: Literal[2]
    Low: Literal[1]


class OperationalPolicy(RegistryRecord):
    police_report_satisfies_incident_report: Literal[True]
    theft_damage_photos_required: Literal[False]
    theft_photo_remark: str = Field(min_length=1)
    third_party_evidence_subject: Literal["third_party_vehicle"]
    shared_evidence_subject: Literal["both_vehicles"]
    late_submission_limit_days: Literal[30]
    unknown_late_reason_route: Literal["Manual review"]
    repeated_claims_default_threshold: int = Field(gt=0, strict=True)
    history_window_months: Literal[12]
    exclude_current_claim: Literal[True]
    history_anchor: Literal["claim_submitted_date"]
    route_precedence: tuple[Route, ...]
    confidence_scores: ConfidenceScores
    human_final_decision_required: Literal[True]

    @model_validator(mode="after")
    def validate_precedence(self):
        if self.route_precedence != (
            "Rejection review",
            "Fraud review",
            "Manual review",
            "Standard processing",
        ):
            raise ValueError("Routing precedence differs from the agreed interpretation")
        return self


class EffectivePolicy(RegistryRecord):
    registry_fingerprint: str
    source_policy_version: str
    interpretation_version: str
    operational: OperationalPolicy
    repeated_claims_threshold: int = Field(gt=0, strict=True)

    @property
    def fingerprint(self) -> str:
        return _fingerprint(self)


class PolicyRegistry(RegistryRecord):
    schema_version: Literal["1.0.0"]
    source_policy_version: str = Field(min_length=1)
    interpretation_version: str = Field(min_length=1)
    source: PolicySource
    source_context: SourceContext
    source_rules: tuple[SourceRule, ...]
    interpretations: tuple[Interpretation, ...] = Field(min_length=1)
    operational: OperationalPolicy

    @model_validator(mode="after")
    def validate_integrity(self):
        ids = [r.id for r in self.source_rules]
        if len(ids) != len(set(ids)) or set(ids) != EXPECTED_RULE_IDS:
            raise ValueError("Registry must contain each of the 21 assignment source rules once")
        if len({r.key for r in self.source_rules}) != len(ids):
            raise ValueError("Source rule keys must be unique")
        prefixes = {
            "covered_event": "COV",
            "exclusion": "EXC",
            "document_requirement": "DOC",
            "routing": "ROUTE",
        }
        if any(not r.id.startswith(prefixes[r.category] + "-") for r in self.source_rules):
            raise ValueError("Source rule categories and identifiers disagree")
        if any(
            (r.category == "document_requirement") != (r.applies_to is not None)
            for r in self.source_rules
        ):
            raise ValueError("Every document rule must identify its applicability")
        interpretation_ids = [i.id for i in self.interpretations]
        if (
            len(interpretation_ids) != len(set(interpretation_ids))
            or set(interpretation_ids) != EXPECTED_INTERPRETATION_IDS
        ):
            raise ValueError("Registry must contain all 12 agreed interpretations once")
        for item in self.interpretations:
            if not set(item.source_rule_ids) <= set(ids):
                raise ValueError("Interpretation refers to an unknown source rule")
        if set(self.source.pdf_pages) != {5, 6}:
            raise ValueError("Assignment policy source pages must be 5 and 6")
        return self

    @property
    def fingerprint(self) -> str:
        return _fingerprint(self)

    def effective(self, *, repeated_claims_threshold: int | None = None) -> EffectivePolicy:
        """Resolve a run's threshold without mutating source or accepted defaults."""
        threshold = (
            self.operational.repeated_claims_default_threshold
            if repeated_claims_threshold is None
            else repeated_claims_threshold
        )
        return EffectivePolicy(
            registry_fingerprint=self.fingerprint,
            source_policy_version=self.source_policy_version,
            interpretation_version=self.interpretation_version,
            operational=self.operational,
            repeated_claims_threshold=threshold,
        )

    def grounding_context(self, *, repeated_claims_threshold: int | None = None) -> str:
        """Render the complete registry with source and interpretation authority separated."""
        lines = [
            f"SOURCE POLICY: {self.source_policy_version}",
            f"Source: {self.source.filename}, section {self.source.section}, PDF pages 5-6.",
            "Source context: " + self.source_context.model_dump_json(),
        ]
        lines.extend(
            f"[{r.id}; PDF p.{r.pdf_page}; {r.key}] {r.source_text}" for r in self.source_rules
        )
        lines.append(f"USER-CONFIRMED PROTOTYPE INTERPRETATIONS: {self.interpretation_version}")
        lines.extend(
            f"[{i.id}; relates to {', '.join(i.source_rule_ids)}] {i.decision}"
            for i in self.interpretations
        )
        lines.append("INTERPRETATION CONFIGURATION: " + self.operational.model_dump_json())
        lines.append("REGISTRY FINGERPRINT: " + self.fingerprint)
        effective = self.effective(repeated_claims_threshold=repeated_claims_threshold)
        lines.append(
            "Use the EFFECTIVE RUN CONFIGURATION threshold below. "
            "The interpretation text preserves the accepted configurable default."
        )
        lines.append("EFFECTIVE RUN CONFIGURATION: " + effective.model_dump_json())
        lines.append("EFFECTIVE FINGERPRINT: " + effective.fingerprint)
        return "\n".join(lines)


def _fingerprint(record: BaseModel) -> str:
    canonical = json.dumps(record.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class PolicyRegistryError(ValueError):
    """A registry cannot be used; never silently fall back to an incomplete policy."""


def load_policy(path: Path | None = None) -> PolicyRegistry:
    """Load the packaged registry, or validate an explicitly supplied local registry."""
    try:
        resource = (
            path
            if path is not None
            else files("claim_triage").joinpath("resources", "policy_rules.json")
        )
        return PolicyRegistry.model_validate_json(resource.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValidationError) as exc:
        raise PolicyRegistryError(
            "Policy registry could not be read or failed integrity validation"
        ) from exc
