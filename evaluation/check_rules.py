"""Reproduce deterministic scenario checks with explicitly manual narrative facts."""

import argparse
import hashlib
import json
import platform
from importlib.resources import files
from pathlib import Path

from claim_triage.evaluation_cases import load_scenario_catalog
from claim_triage.facts import ClaimFacts
from claim_triage.policy import load_policy
from claim_triage.rules import evaluate_claim


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=root / "reports/rules")
    args = parser.parse_args()
    registry = load_policy()
    claims, expectations = load_scenario_catalog(
        root / "data/cases", root / "evaluation/expectations.json", registry
    )
    by_id = {claim.claim_id: claim for claim in claims}
    cases = []
    for target in expectations.cases:
        fact_path = root / "data/rule_facts" / (target.case_id + ".json")
        raw_facts = fact_path.read_bytes()
        facts = ClaimFacts.model_validate_json(raw_facts)
        if facts.interpretation_source != "manual_test":
            raise ValueError("This check is explicitly for manual test observations")
        result = evaluate_claim(by_id[target.claim_id], facts=facts, registry=registry)
        checks = {
            "routing": result.recommended_routing
            == target.reference_assessment.recommended_routing,
            "coverage": result.initial_coverage_assessment in target.allowed_coverage_assessments,
            "missing_information": {f.code for f in result.missing_information}
            == set(target.expected_missing_information_codes),
            "risk_flags": {f.code for f in result.risk_flags} == set(target.expected_risk_codes),
            "remarks": result.remarks == target.reference_assessment.remarks,
        }
        cases.append(
            {
                "case_id": target.case_id,
                "claim_sha256": target.input_sha256,
                "manual_facts_sha256": hashlib.sha256(raw_facts).hexdigest(),
                "checks_against_human_targets": checks,
                "passed": all(checks.values()),
                "actual_policy_result": result.model_dump(mode="json"),
            }
        )
    passed = sum(case["passed"] for case in cases)
    report = {
        "schema_version": "1.0.0",
        "artifact_kind": "deterministic_policy_check_results",
        "interpretation_source": "manual_test",
        "ai_generated": False,
        "api_requests_made": 0,
        "python_version": platform.python_version(),
        "implementation_fingerprints": {
            name: hashlib.sha256(files("claim_triage").joinpath(name).read_bytes()).hexdigest()
            for name in ["rules.py", "facts.py", "policy.py", "schemas.py"]
        },
        "case_count": len(cases),
        "passed_count": passed,
        "all_policy_targets_matched": passed == len(cases),
        "cases": cases,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "results.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "policy_cases_passed": passed,
                "policy_cases_total": len(cases),
                "api_requests_made": 0,
                "interpretation_source": "manual_test",
            }
        )
    )
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
