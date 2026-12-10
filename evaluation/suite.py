"""Evaluation-only catalogs/scoring. Never imported by the application runtime."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from claim_triage.evaluation_cases import load_scenario_catalog
from claim_triage.fixtures import load_claim_case
from claim_triage.policy import load_policy
from claim_triage.schemas import validate_output_context

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Case:
    id: str
    claim: object
    target: dict
    event: str | None
    observations: dict
    threshold: int = 3
    cohort: str = "core"


def catalog(include_challenges=False):
    registry = load_policy()
    _, expectations = load_scenario_catalog(
        ROOT / "data/cases", ROOT / "evaluation/expectations.json", registry
    )
    targets = {
        e.case_id: {
            "route": e.reference_assessment.recommended_routing,
            "coverage": list(e.allowed_coverage_assessments),
            "missing": list(e.expected_missing_information_codes),
            "risk": list(e.expected_risk_codes),
            "remarks": list(e.reference_assessment.remarks),
        }
        for e in expectations.cases
    }
    rows = json.loads((ROOT / "evaluation/interpretation_targets.json").read_text())["cases"]
    if include_challenges:
        challenges = json.loads((ROOT / "evaluation/challenges.json").read_text())
        if challenges["policy"] != registry.effective().model_dump(mode="json"):
            raise ValueError("Challenge expectations do not match the policy snapshot")
        rows += challenges["cases"]
    cases = []
    for row in rows:
        if hashlib.sha256((ROOT / row["file"]).read_bytes()).hexdigest() != row["input_sha256"]:
            raise ValueError("Evaluation input changed without expectation review")
        claim = load_claim_case(ROOT / row["file"])
        cases.append(
            Case(
                row["id"],
                claim,
                row.get("target", targets.get(row["id"])),
                row["event"],
                row["observations"],
                row.get("threshold", 3),
                row.get("cohort", "core"),
            )
        )
    if len({c.id for c in cases}) != len(cases):
        raise ValueError("Evaluation IDs must be unique")
    return cases


def score(case, run):
    output, result, facts = run.output, run.policy_result, run.interpreted_facts
    validate_output_context(case.claim, output, load_policy(), effective_policy=result.policy)
    observed = {o.name: o.value for o in facts.observations} if facts else None
    checks = {
        "route": output.recommended_routing == case.target["route"],
        "coverage": output.initial_coverage_assessment in case.target["coverage"],
        "missing": {f.code for f in result.missing_information} == set(case.target["missing"]),
        "risk": {f.code for f in result.risk_flags} == set(case.target["risk"]),
        "remarks": list(output.remarks) == case.target["remarks"],
    }
    extraction = (
        facts is not None and facts.event_type == case.event and observed == case.observations
    )
    return {
        "core_checks": checks,
        "core_pass": all(checks.values()),
        "extraction_exact_match": extraction,
        "expected_event": case.event,
        "observed_event": facts.event_type if facts else None,
        "expected_observations": case.observations,
        "observed_observations": observed,
        "completed": output.metadata.processing_status == "completed",
        "targeted_pass": all(checks.values())
        and extraction
        and output.metadata.processing_status == "completed",
        "note": "Targeted checks are not a general truth judgment; confidence is advisory.",
    }


def source_hashes():
    names = [
        "config.py",
        "facts.py",
        "llm_contracts.py",
        "ollama_provider.py",
        "policy.py",
        "prompting.py",
        "provider.py",
        "reliability.py",
        "rules.py",
        "schemas.py",
        "service.py",
    ]
    paths = [ROOT / "src/claim_triage" / name for name in names]
    paths += sorted((ROOT / "src/claim_triage/resources/prompts").glob("*.md"))
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def evaluator_hashes():
    paths = [
        ROOT / "evaluation" / name
        for name in (
            "suite.py",
            "run_evaluation.py",
            "interpretation_targets.json",
            "challenges.json",
            "expectations.json",
        )
    ]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
