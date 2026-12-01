"""Integrity, provenance, and runtime override checks for the policy boundary."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from claim_triage.config import EXCLUDE_CURRENT_CLAIM, HISTORY_WINDOW_MONTHS, Settings
from claim_triage.policy import PolicyRegistryError, load_policy


def test_source_inventory_and_user_assumptions_stay_distinct():
    registry = load_policy()
    groups = {}
    for rule in registry.source_rules:
        groups.setdefault(rule.category, set()).add(rule.key)
    assert groups["covered_event"] == {
        "collision",
        "theft",
        "fire",
        "flood",
        "third_party_property_damage",
    }
    assert len(groups["exclusion"]) == 5
    assert len(groups["document_requirement"]) == 7
    assert len(groups["routing"]) == 4
    photos = next(r for r in registry.source_rules if r.key == "damage_photos")
    assert photos.source_text == "Photos of damage"
    assert registry.source_context.universal_documents == "For all claims:"
    assert registry.operational.theft_damage_photos_required is False
    assert next(r for r in registry.source_rules if r.id == "DOC-06").applies_to == "theft"
    assert next(r for r in registry.source_rules if r.id == "DOC-07").applies_to == (
        "third_party_damage"
    )
    assert "USER-CONFIRMED" in registry.grounding_context()
    assert registry.grounding_context().index("[DOC-04;") < registry.grounding_context().index(
        "USER-CONFIRMED"
    )


@pytest.mark.parametrize(
    "corruption", ["missing", "duplicate", "interpretation", "reference", "extra", "precedence"]
)
def test_corrupted_policy_fails_closed(tmp_path, corruption):
    data = load_policy().model_dump(mode="json")
    if corruption == "missing":
        data["source_rules"].pop()
    elif corruption == "duplicate":
        data["source_rules"].append(data["source_rules"][0])
    elif corruption == "interpretation":
        data["interpretations"].pop()
    elif corruption == "reference":
        data["interpretations"][0]["source_rule_ids"] = ["DOC-99"]
    elif corruption == "extra":
        data["operational"]["automatic_approval"] = True
    else:
        data["operational"]["route_precedence"].reverse()
    path = tmp_path / "broken.json"
    path.write_text(json.dumps(data))
    with pytest.raises(PolicyRegistryError):
        load_policy(path)


@pytest.mark.parametrize("content", ["{invalid", "[]"])
def test_malformed_policy_fails_closed(tmp_path, content):
    path = tmp_path / "broken.json"
    path.write_text(content)
    with pytest.raises(PolicyRegistryError):
        load_policy(path)


def test_missing_policy_fails_closed(tmp_path):
    with pytest.raises(PolicyRegistryError):
        load_policy(tmp_path / "absent.json")


def test_threshold_override_preserves_source_and_changes_run_fingerprint(monkeypatch):
    registry = load_policy()
    original_fingerprint = registry.fingerprint
    monkeypatch.setenv("REPEATED_CLAIMS_THRESHOLD", "4")
    settings = Settings(_env_file=None)
    default = registry.effective()
    overridden = registry.effective(repeated_claims_threshold=settings.repeated_claims_threshold)
    assert default.repeated_claims_threshold == 3
    assert overridden.repeated_claims_threshold == 4
    assert default.fingerprint != overridden.fingerprint
    assert registry.fingerprint == original_fingerprint
    assert default.operational.history_window_months == HISTORY_WINDOW_MONTHS
    assert default.operational.exclude_current_claim == EXCLUDE_CURRENT_CLAIM


@pytest.mark.parametrize("threshold", [0, -1, True, 3.5])
def test_invalid_runtime_override_is_rejected(threshold):
    with pytest.raises(ValidationError):
        load_policy().effective(repeated_claims_threshold=threshold)


def test_policy_check_is_offline_and_does_not_expose_key(monkeypatch, capsys):
    from claim_triage.cli import main

    secret = "synthetic-policy-test-secret"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    monkeypatch.setenv("REPEATED_CLAIMS_THRESHOLD", "4")
    assert main(["check-policy"]) == 0
    output = capsys.readouterr().out
    assert secret not in output
    report = json.loads(output)
    assert report["policy_valid"] is True
    assert report["effective_policy"]["repeated_claims_threshold"] == 4


def test_grounding_uses_effective_threshold_and_runs_outside_project(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    registry = load_policy()
    context = registry.grounding_context(repeated_claims_threshold=4)
    effective_line = next(
        line for line in context.splitlines() if line.startswith("EFFECTIVE RUN CONFIGURATION: ")
    )
    effective = json.loads(effective_line.removeprefix("EFFECTIVE RUN CONFIGURATION: "))
    assert effective["repeated_claims_threshold"] == 4
    assert registry.operational.repeated_claims_default_threshold == 3


def test_human_reference_matches_registry():
    registry = load_policy()
    reference = (Path(__file__).parents[1] / "policy" / "policy_rules.md").read_text()
    assert registry.fingerprint in reference
    for rule in registry.source_rules:
        assert f"| {rule.id} | {rule.category} | {rule.source_text} |" in reference
    for interpretation in registry.interpretations:
        assert interpretation.decision in reference
