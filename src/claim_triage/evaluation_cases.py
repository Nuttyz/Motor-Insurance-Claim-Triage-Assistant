"""Human-authored test expectations, kept separate from runtime input loading."""

import hashlib
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator

from claim_triage.fixtures import load_claim_cases
from claim_triage.policy import EffectivePolicy, PolicyRegistry, Route
from claim_triage.schemas import (
    ClaimInput,
    Contract,
    Coverage,
    Fingerprint,
    Identifier,
    ShortText,
    TriageAssessment,
)


class ScenarioExpectation(Contract):
    case_id: Identifier
    claim_id: Identifier
    title: ShortText
    input_file: ShortText
    input_sha256: Fingerprint
    reference_assessment: TriageAssessment
    allowed_coverage_assessments: tuple[Coverage, ...] = Field(min_length=1)
    brief_accepted_routes: tuple[Route, ...] = Field(min_length=1)
    expected_missing_information_codes: tuple[Identifier, ...]
    expected_risk_codes: tuple[Identifier, ...]
    source_rule_ids: tuple[Identifier, ...] = Field(min_length=1)
    interpretation_ids: tuple[Identifier, ...] = Field(min_length=1)
    required_reasoning_points: tuple[ShortText, ...] = Field(min_length=1)
    prohibited_conclusions: tuple[ShortText, ...] = Field(min_length=1)
    confidence_is_advisory: Literal[True] = True

    @model_validator(mode="after")
    def validate_reference(self) -> Self:
        ref = self.reference_assessment
        if ref.initial_coverage_assessment not in self.allowed_coverage_assessments:
            raise ValueError("Reference coverage is outside the accepted coverage set")
        if ref.recommended_routing not in self.brief_accepted_routes:
            raise ValueError("Reference route is outside the assignment's accepted route set")
        for codes, items in [
            (self.expected_missing_information_codes, ref.missing_information),
            (self.expected_risk_codes, ref.risk_flags),
        ]:
            if len(codes) != len(set(codes)) or len(codes) != len(items):
                raise ValueError("Finding codes must be unique and match reference finding counts")
        return self


class ExpectationSet(Contract):
    schema_version: Literal["1.0.0"]
    artifact_kind: Literal["human_authored_expectations"]
    policy: EffectivePolicy
    cases: tuple[ScenarioExpectation, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_case_ids(self) -> Self:
        for ids in ([c.case_id for c in self.cases], [c.claim_id for c in self.cases]):
            if len(ids) != len(set(ids)):
                raise ValueError("Expectation case and claim identifiers must be unique")
        return self


def load_expectations(path: Path, registry: PolicyRegistry) -> ExpectationSet:
    """Evaluation-only API. A changed registry/configuration needs reviewed expectations."""
    expected = ExpectationSet.model_validate_json(path.read_text(encoding="utf-8"))
    if expected.policy != registry.effective():
        raise ValueError("Expectations do not match the registry's default policy/configuration")
    rules = {r.id for r in registry.source_rules}
    interpretations = {i.id for i in registry.interpretations}
    for case in expected.cases:
        if (
            not set(case.source_rule_ids) <= rules
            or not set(case.interpretation_ids) <= interpretations
        ):
            raise ValueError("Expectation cites an unknown policy rule or interpretation")
    return expected


def load_scenario_catalog(
    cases_directory: Path, expectations_path: Path, registry: PolicyRegistry
) -> tuple[tuple[ClaimInput, ...], ExpectationSet]:
    """Evaluation-only: check input/target pairing, not whether a route is correct."""
    claims = load_claim_cases(cases_directory)
    expectations = load_expectations(expectations_path, registry)
    by_id = {claim.claim_id: claim for claim in claims}
    if set(by_id) != {case.claim_id for case in expectations.cases}:
        raise ValueError("Input and expectation claim sets differ")
    by_filename = {path.name: path for path in cases_directory.glob("case_*.json")}
    if len({c.input_file for c in expectations.cases}) != len(expectations.cases):
        raise ValueError("Expected input filenames must be unique")
    for case in expectations.cases:
        if case.input_file not in by_filename:
            raise ValueError("An expected input filename was not found")
        raw = by_filename[case.input_file].read_bytes()
        if hashlib.sha256(raw).hexdigest() != case.input_sha256:
            raise ValueError("An input changed without a matching expectation review")
        if ClaimInput.model_validate_json(raw).claim_id != case.claim_id:
            raise ValueError("An input file contains a different claim identifier")
    return claims, expectations
