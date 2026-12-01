"""Validate scenario construction and target integrity, not engine/model accuracy."""

import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from claim_triage.cli import main
from claim_triage.evaluation_cases import load_expectations, load_scenario_catalog
from claim_triage.fixtures import load_claim_case, load_claim_cases
from claim_triage.policy import load_policy
from claim_triage.schemas import resolve_pointer

ROOT = Path(__file__).parents[1]
CASES = ROOT / "data" / "cases"
EXPECTATIONS = ROOT / "evaluation" / "expectations.json"
BASE_DOCUMENTS = {
    "claim_form",
    "driving_license",
    "vehicle_registration",
    "damage_photos",
    "incident_report",
}


def case(number):
    return load_claim_case(CASES / f"case_{number}.json")


def submitted(claim):
    return {d.document_type for d in claim.documents_submitted if d.status == "submitted"}


def leaf_pointers(value, path=""):
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from leaf_pointers(item, path + "/" + key.replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, list) and value:
        for i, item in enumerate(value):
            yield from leaf_pointers(item, path + "/" + str(i))
    else:
        yield path


def test_catalog_has_five_inputs_and_human_targets_without_live_results():
    claims, targets = load_scenario_catalog(CASES, EXPECTATIONS, load_policy())
    assert len(claims) == len(targets.cases) == 5
    assert [c.reference_assessment.recommended_routing for c in targets.cases] == [
        "Manual review",
        "Rejection review",
        "Manual review",
        "Fraud review",
        "Manual review",
    ]
    assert targets.artifact_kind == "human_authored_expectations"
    assert all(c.confidence_is_advisory for c in targets.cases)
    assert all("metadata" not in c.reference_assessment.model_dump() for c in targets.cases)


def test_case_1_has_only_the_two_intended_third_party_gaps():
    claim = case(1)
    assert submitted(claim) == BASE_DOCUMENTS
    assert claim.third_party_involved is True
    missing = {
        (d.document_type, d.subject) for d in claim.documents_submitted if d.status == "missing"
    }
    assert missing == {
        ("third_party_contact", "third_party_vehicle"),
        ("damage_evidence", "third_party_vehicle"),
    }
    photos = [d for d in claim.documents_submitted if d.document_type == "damage_photos"]
    assert len(photos) == 1 and photos[0].subject == "customer_vehicle"
    history = claim.customer_claim_history
    assert (history.prior_claim_count, history.observation_window_months) == (1, 24)
    assert history.claim_records[0].submitted_date < date(2025, 11, 22)


def test_case_2_is_complete_using_police_report_equivalence():
    claim = case(2)
    assert submitted(claim) == (BASE_DOCUMENTS - {"incident_report"}) | {"police_report"}
    assert all(d.status == "submitted" for d in claim.documents_submitted)
    assert "illegal street race" in claim.claim_description
    assert claim.customer_claim_history.prior_claim_count == 0
    assert load_policy().operational.police_report_satisfies_incident_report is True


def test_case_3_lacks_police_report_but_not_routine_background():
    claim = case(3)
    assert claim.event_type == "theft"
    assert submitted(claim) == BASE_DOCUMENTS - {"damage_photos"}
    assert {d.document_type for d in claim.documents_submitted if d.status == "missing"} == {
        "police_report"
    }
    assert not any(d.document_type == "damage_photos" for d in claim.documents_submitted)
    target = load_expectations(EXPECTATIONS, load_policy()).cases[2]
    assert target.expected_missing_information_codes == ("police_report",)
    assert target.reference_assessment.remarks == (load_policy().operational.theft_photo_remark,)


def test_case_4_has_four_prior_claims_and_exactly_one_unclear_photo():
    claim = case(4)
    assert submitted(claim) == BASE_DOCUMENTS
    assert claim.event_type == "collision" and claim.third_party_involved is False
    assert "severe front-end damage" in claim.claim_description
    photos = [d for d in claim.documents_submitted if d.document_type == "damage_photos"]
    assert len(photos) == 1 and photos[0].quality == "unclear"
    history = claim.customer_claim_history
    assert (history.prior_claim_count, history.observation_window_months) == (4, 12)
    assert len(history.claim_records) == 4
    for previous in history.claim_records:
        assert previous.claim_id != claim.claim_id
        assert date(2025, 11, 22) <= previous.submitted_date < claim.claim_submitted_date


def test_case_5_is_exactly_45_days_late_with_unknown_reason_validity():
    claim = case(5)
    assert claim.event_type == "flood"
    assert (claim.claim_submitted_date - claim.incident_date).days == 45
    assert claim.reported_submission_delay_days == 45
    assert claim.late_submission_reason is None
    assert claim.late_reason_validity == "unknown"
    assert claim.late_reason_assessment_source is None
    assert submitted(claim) == BASE_DOCUMENTS
    target = load_expectations(EXPECTATIONS, load_policy()).cases[4]
    assert target.reference_assessment.recommended_routing == "Manual review"
    assert set(target.brief_accepted_routes) == {"Manual review", "Rejection review"}
    assert target.expected_missing_information_codes == ("late_submission_reason",)


@pytest.mark.parametrize("number", range(1, 6))
def test_each_fixture_has_complete_background_and_leaf_level_provenance(number):
    claim = case(number)
    for value in [
        claim.customer_id,
        claim.vehicle,
        claim.incident_date,
        claim.claim_submitted_date,
        claim.claim_description,
        claim.customer_claim_history,
    ]:
        assert value is not None
    assert claim.claim_id.startswith("SYN-") and claim.customer_id.startswith("SYN-")
    assert claim.outside_permitted_geography is False
    if number != 5:
        assert (claim.claim_submitted_date - claim.incident_date).days == 2
    raw = claim.model_dump(mode="json", exclude={"provenance"})
    paths = [item.field_pointer for item in claim.provenance]
    assert len(paths) == len(set(paths))
    assert set(paths) == set(leaf_pointers(raw))
    for item in claim.provenance:
        resolve_pointer(raw, item.field_pointer)
        assert item.source_reference and item.note
        if item.field_pointer.endswith("/document_id"):
            assert item.origin == "mocked_background"
    for doc in claim.documents_submitted:
        if doc.status == "missing":
            assert doc.original_label is None


def test_original_summaries_are_separate_from_completed_inputs():
    source = json.loads((ROOT / "data/source_cases.json").read_text())
    assert source["source_sha256"] == load_policy().source.sha256
    assert source["pdf_page"] == 7 and len(source["cases"]) == 5
    original = source["cases"][0]["input_summary"]
    assert "driving license" not in original
    assert "driving_license" in submitted(case(1))
    assert source["cases"][4]["input_summary"].endswith("not provided.")


def test_runtime_loader_needs_no_expectations_and_inputs_contain_no_answers(tmp_path):
    for path in CASES.glob("case_*.json"):
        shutil.copy(path, tmp_path / path.name)
    claims = load_claim_cases(tmp_path)
    assert len(claims) == 5
    for claim in claims:
        raw = claim.model_dump_json()
        for forbidden in [
            "reference_assessment",
            "recommended_routing",
            "expected_risk_codes",
            "Manual review",
            "Rejection review",
            "Fraud review",
            "Standard processing",
        ]:
            assert forbidden not in raw
    payload = case(1).model_dump(mode="json")
    payload["reference_assessment"] = {"recommended_routing": "Manual review"}
    (tmp_path / "case_1.json").write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        load_claim_cases(tmp_path)


@pytest.mark.parametrize("mutation", ["input", "missing_target", "unknown_rule", "duplicate_case"])
def test_catalog_detects_stale_inputs_and_broken_targets(tmp_path, mutation):
    inputs = tmp_path / "cases"
    shutil.copytree(CASES, inputs)
    target_path = tmp_path / "expectations.json"
    targets = json.loads(EXPECTATIONS.read_text())
    if mutation == "input":
        payload = json.loads((inputs / "case_1.json").read_text())
        payload["vehicle"] = "Changed synthetic vehicle"
        (inputs / "case_1.json").write_text(json.dumps(payload))
    elif mutation == "missing_target":
        targets["cases"].pop()
    elif mutation == "unknown_rule":
        targets["cases"][0]["source_rule_ids"] = ["COV-99"]
    else:
        targets["cases"].append(targets["cases"][0])
    target_path.write_text(json.dumps(targets))
    with pytest.raises(ValueError):
        load_scenario_catalog(inputs, target_path, load_policy())


def test_catalog_rejects_wrong_policy_version_and_empty_case_directory(tmp_path):
    with pytest.raises(ValueError):
        load_claim_cases(tmp_path)
    changed = load_policy().model_copy(update={"interpretation_version": "different"})
    with pytest.raises(ValueError):
        load_expectations(EXPECTATIONS, changed)


def test_scenario_cli_is_offline_and_does_not_claim_an_evaluation(monkeypatch, capsys):
    monkeypatch.setenv("LLM_PROVIDER", "unconfigured-and-unneeded")
    assert (
        main(["check-scenarios", "--cases-dir", str(CASES), "--expectations", str(EXPECTATIONS)])
        == 0
    )
    output = json.loads(capsys.readouterr().out)
    assert output["scenarios_valid"] is True and output["case_count"] == 5
    assert output["claim_evaluation_performed"] is False and output["api_requests_made"] == 0


def test_scenario_cli_failure_is_clear_and_does_not_echo_private_values(tmp_path, capsys):
    private = "synthetic-private-input"
    (tmp_path / "case_1.json").write_text(private)
    assert (
        main(["check-scenarios", "--cases-dir", str(tmp_path), "--expectations", str(EXPECTATIONS)])
        == 2
    )
    output = capsys.readouterr().out
    assert private not in output
    assert json.loads(output)["scenarios_valid"] is False
