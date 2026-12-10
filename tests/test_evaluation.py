"""Evaluation integrity and regression checks; synthetic transport is not live accuracy."""

import asyncio
import json
from pathlib import Path

import httpx
import pytest
from provider_harness import config, local_harness

from claim_triage.facts import ClaimFacts, FactObservation
from claim_triage.llm_contracts import LocalObservation
from claim_triage.ollama_provider import OllamaProvider
from claim_triage.policy import load_policy
from claim_triage.rules import evaluate_claim
from claim_triage.service import triage_claim

ROOT = Path(__file__).parents[1]


@pytest.fixture
def evaluation(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "evaluation"))
    import run_evaluation
    import run_failures
    import suite

    return suite, run_evaluation, run_failures


def manual_facts(case):
    refs = [{"source_pointer": "/claim_description", "quote": case.claim.claim_description}]
    return ClaimFacts(
        claim_id=case.claim.claim_id,
        interpretation_source="manual_test",
        event_type=case.event,
        event_evidence=refs if case.event else [],
        observations=[
            {"name": n, "value": v, "evidence": refs} for n, v in case.observations.items()
        ],
    )


def test_all_reviewed_targets_match_deterministic_checks(evaluation):
    suite, _, _ = evaluation
    cases = suite.catalog(True)
    assert len(cases) == 29 and len({c.id for c in cases}) == 29
    for case in cases:
        result = evaluate_claim(
            case.claim,
            facts=manual_facts(case),
            effective_policy=load_policy().effective(repeated_claims_threshold=case.threshold),
        )
        assert result.recommended_routing == case.target["route"], case.id
        assert result.initial_coverage_assessment in case.target["coverage"], case.id
        assert {f.code for f in result.missing_information} == set(case.target["missing"]), case.id
        assert {f.code for f in result.risk_flags} == set(case.target["risk"]), case.id
        assert list(result.remarks) == case.target["remarks"], case.id


def test_catalog_detects_stale_inputs_and_policy(evaluation, monkeypatch):
    suite, _, _ = evaluation
    read = Path.read_text

    def changed(path, *args, **kwargs):
        value = read(path, *args, **kwargs)
        if path.name == "challenges.json":
            data = json.loads(value)
            data["cases"][0]["input_sha256"] = "0" * 64
            return json.dumps(data)
        return value

    monkeypatch.setattr(Path, "read_text", changed)
    with pytest.raises(ValueError, match="expectation review"):
        suite.catalog(True)


def test_no_live_flag_never_contacts_a_provider(evaluation, monkeypatch, capsys):
    _, runner, _ = evaluation

    def forbidden(*args):
        pytest.fail("Offline catalog validation must not initialize settings or inference")

    monkeypatch.setattr(runner, "Settings", forbidden)
    monkeypatch.setattr("sys.argv", ["run_evaluation.py", "--suite", "all"])
    assert runner.main() == 0
    assert json.loads(capsys.readouterr().out)["model_requests"] == 0


def test_evaluation_files_are_never_overwritten(evaluation, tmp_path):
    _, runner, _ = evaluation
    path = tmp_path / "record.json"
    runner.save(path, {"original": True})
    with pytest.raises(FileExistsError):
        runner.save(path, {"replacement": True})
    assert json.loads(path.read_text()) == {"original": True}


def test_simulated_failures_are_repeatable_and_explicit(evaluation):
    _, _, faults = evaluation
    rows = asyncio.run(faults.run_faults(2))
    assert len(rows) == 40 and all(r["passed"] for r in rows)
    assert all(r["actual_inference"] is False and r["attempts"] <= 4 for r in rows)


@pytest.mark.parametrize("number,labels", [(1, ["High", "Medium"]), (5, ["Medium", "Low"])])
def test_actual_local_wire_hides_defaults_and_constrains_confidence(number, labels):
    from claim_triage.fixtures import load_claim_case

    handler = local_harness(number)
    bodies = []

    async def capture(request):
        bodies.append(json.loads(request.content))
        return await handler(request)

    async def run():
        settings = config()
        async with httpx.AsyncClient(
            base_url=settings.ollama_base_url, transport=httpx.MockTransport(capture)
        ) as client:
            return await triage_claim(
                load_claim_case(ROOT / f"data/cases/case_{number}.json"),
                settings,
                provider=OllamaProvider(settings, client=client),
            )

    result = asyncio.run(run())
    narrative = json.loads(bodies[0]["messages"][1]["content"])["CLAIM_DATA"]
    assert set(narrative) == {"claim_description", "documents_submitted"}
    assert all(set(d) == {"description"} for d in narrative["documents_submitted"])
    assert bodies[1]["format"]["title"] == "LocalWritingDraft"
    assert bodies[1]["format"]["properties"]["confidence_level"]["enum"] == labels
    assert "confidence_score" not in bodies[1]["format"]["properties"]
    assert result.output.confidence_level == "Medium" and result.output.confidence_score == 2
    assert result.reliability_version == "3.2.0"


@pytest.mark.parametrize(
    "value,expected", [("present", True), ("explicitly_denied", False), ("unresolved", None)]
)
def test_local_presence_labels_do_not_confuse_absence_with_denial(value, expected):
    from claim_triage.llm_contracts import LocalInterpretationDraft, LocalObservations

    slots = dict.fromkeys(LocalObservations.model_fields)
    slots["illegal_racing"] = {
        "value": value,
        "evidence": [{"source_pointer": "/claim_description", "quote": "Reported racing status."}],
    }
    draft = LocalInterpretationDraft(event=None, observations=slots).common_draft()
    assert draft.observations[0].value is expected
    assert len(draft.observations) == 1


@pytest.mark.parametrize("value", [True, False, "false"])
def test_boolean_or_absence_defaults_are_not_valid_local_presence_labels(value):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        LocalObservation(
            value=value, evidence=[{"source_pointer": "/claim_description", "quote": "Text"}]
        )


def test_degraded_specialist_result_is_not_scored_as_completed_ai_success(evaluation):
    suite, _, faults = evaluation
    claim = faults.claim_variant("rejection")
    settings = config(max_corrections=1)
    run = asyncio.run(
        triage_claim(
            claim, settings, provider=faults.FaultProvider(claim, {"explain": ["refusal"]})
        )
    )
    case = suite.Case(
        "degraded",
        claim,
        {
            "route": "Rejection review",
            "coverage": ["Not covered"],
            "missing": [],
            "risk": ["geographic_exclusion"],
            "remarks": [],
        },
        "collision",
        {},
    )
    result = suite.score(case, run)
    assert result["core_pass"] and result["extraction_exact_match"]
    assert not result["completed"] and not result["targeted_pass"]


def test_standard_processing_references_include_checked_completeness_and_history(evaluation):
    from claim_triage.reliability import reference_plan

    suite, _, _ = evaluation
    case = next(c for c in suite.catalog() if c.id == "standard")
    facts = manual_facts(case)
    result = evaluate_claim(case.claim, facts=facts)
    assert result.recommended_routing == "Standard processing"
    for ref in reference_plan(case.claim, facts, result)[1:]:
        assert {
            "/documents_submitted",
            "/customer_claim_history",
            "/claim_submitted_date",
            "/event_type",
            "/outside_permitted_geography",
        } <= {e.source_pointer for e in ref.evidence}


def test_live_evaluation_rejects_a_remote_provider(evaluation, monkeypatch, capsys):
    from claim_triage.config import Settings

    _, runner, _ = evaluation
    monkeypatch.setattr(
        runner,
        "Settings",
        lambda **kw: Settings(
            _env_file=None,
            llm_provider="openai",
            model_name="unused",
            openai_api_key="synthetic-should-never-be-sent",
        ),
    )
    monkeypatch.setattr("sys.argv", ["run_evaluation.py", "--live"])
    assert runner.main() == 2
    assert "synthetic-should-never-be-sent" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "name,issue",
    [
        ("unknown_inventory", "unknown_inventory_asserted_missing"),
        ("filing_31", "unknown_reason_asserted_invalid"),
        ("geography_conflict", "unsupported_geography_policy_gap"),
    ],
)
def test_archived_candidate_prose_regressions(name, issue):
    from claim_triage.llm_contracts import WritingDraft
    from claim_triage.reliability import ConsistencyError, check_writing, reference_plan
    from claim_triage.schemas import ClaimInput
    from claim_triage.service import LLMRun

    folder = ROOT / "reports/evaluation/final_20261202T044923Z_4e963174"
    run = LLMRun.model_validate_json((folder / f"{name}_repeat_1.run.json").read_text())
    claim = ClaimInput.model_validate_json((folder / f"{name}_repeat_1.input.json").read_text())
    draft = WritingDraft.model_validate(
        {k: getattr(run.output, k) for k in WritingDraft.model_fields}
    )
    with pytest.raises(ConsistencyError) as error:
        check_writing(
            draft,
            claim,
            run.interpreted_facts,
            run.policy_result,
            reference_plan(claim, run.interpreted_facts, run.policy_result),
        )
    assert issue in error.value.issues


def test_null_event_cannot_carry_or_require_evidence():
    from pydantic import ValidationError

    from claim_triage.llm_contracts import LocalInterpretationDraft, LocalObservations

    slots = dict.fromkeys(LocalObservations.model_fields)
    draft = LocalInterpretationDraft(event=None, observations=slots).common_draft()
    assert draft.event_type is None and draft.event_evidence == ()
    with pytest.raises(ValidationError):
        LocalInterpretationDraft(
            event={"event_type": "collision", "evidence": []}, observations=slots
        )


@pytest.mark.parametrize(
    "sentence,allowed",
    [
        (
            "The absence of a valid reason may lead to exclusion, but validity remains unknown.",
            True,
        ),
        ("The absence of a valid reason does not establish an exclusion.", True),
        ("The absence of a valid reason establishes an exclusion.", False),
    ],
)
def test_unknown_reason_distinguishes_hypothesis_from_assertion(evaluation, sentence, allowed):
    from claim_triage.llm_contracts import WritingDraft
    from claim_triage.reliability import ConsistencyError, check_writing, reference_plan

    suite, _, _ = evaluation
    case = next(c for c in suite.catalog(True) if c.id == "filing_31")
    facts = manual_facts(case)
    result = evaluate_claim(case.claim, facts=facts)
    draft = WritingDraft(
        claim_summary="A collision was reported.",
        reasoning="Manual review. Validity remains unknown.",
        confidence_level="Medium",
        confidence_score=2,
        confidence_rationale=sentence,
    )
    refs = reference_plan(case.claim, facts, result)
    if allowed:
        check_writing(draft, case.claim, facts, result, refs)
    else:
        with pytest.raises(ConsistencyError):
            check_writing(draft, case.claim, facts, result, refs)


def test_unsupported_negative_observation_is_corrected_or_degraded(evaluation):
    suite, _, faults = evaluation
    case = next(c for c in suite.catalog() if c.id == "standard")

    class Provider(faults.FaultProvider):
        async def generate(self, **kwargs):
            reply = await super().generate(**kwargs)
            from claim_triage.llm_contracts import InterpretationDraft
            from claim_triage.provider import ProviderReply

            if kwargs["response_model"] is InterpretationDraft:
                draft = reply.value.model_copy(
                    update={
                        "observations": (
                            FactObservation(
                                name="illegal_racing",
                                value=False,
                                evidence=[
                                    {
                                        "source_pointer": "/claim_description",
                                        "quote": case.claim.claim_description,
                                    }
                                ],
                            ),
                        )
                    }
                )
                return ProviderReply(draft, None, "synthetic", None)
            return reply

    result = asyncio.run(
        triage_claim(case.claim, config(max_corrections=1), provider=Provider(case.claim, {}))
    )
    assert result.output.metadata.processing_status == "degraded"
    assert result.interpreted_facts is None
    assert "negative_observation_without_denial" in result.calls[0].validation_issues
