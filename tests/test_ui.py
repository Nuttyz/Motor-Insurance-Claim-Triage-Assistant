"""Real Streamlit reruns through synthetic local HTTP; not live model evaluation."""

import asyncio
import json
from pathlib import Path

import httpx
import pytest
import streamlit as st
from pydantic import BaseModel
from streamlit.testing.v1 import AppTest
from test_triage_cli import SECRET

from claim_triage import ui
from claim_triage.config import Settings
from claim_triage.schemas import OUTPUT_HEADINGS, TriageOutput
from claim_triage.ui_support import (
    MAX_INPUT_BYTES,
    UIError,
    assess_local,
    assessment_signature,
    edited_claim,
    load_demo,
    parse_history,
)

ROOT = Path(__file__).parents[1]
pytest_plugins = ["test_triage_cli"]


def app(number=0):
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=15).run()
    if number:
        at.selectbox(key="case_picker").select(number).run()
        at.button(key="load_case").click().run()
    assert not at.exception
    return at


def field_key(at, name):
    return f"input_{at.session_state['editor_epoch']}_{name}"


def assessment(at):
    return at.session_state["assessment"]


def no_result(at):
    assert "assessment" not in at.session_state
    assert not at.get("download_button") and not at.exception


@pytest.mark.parametrize("number", range(1, 6))
def test_form_to_real_service_all_cases_without_changing_fixtures(local, number):
    local["number"] = number
    at = app(number)
    assert not local["requests"]
    at.button(key="run").click().run()
    assert not at.exception and not at.error
    saved = assessment(at)
    assert saved.claim == load_demo(number)
    assert saved.run.output.metadata.processing_status == "completed"
    assert saved.run.output.metadata.provider == "ollama"
    assert local["requests"] == ["/api/version", "/api/tags", "/api/chat", "/api/chat"]
    headings = [h.value for h in at.subheader]
    positions = [headings.index(label) for _, label in OUTPUT_HEADINGS]
    assert positions == sorted(positions)
    assert any("human claim officer" in e.value for e in at.info)
    assert SECRET not in str(at)
    if number == 3:
        assert any("photo requirement is skipped" in e.value for e in at.text)


def test_new_claim_preserves_unknowns_and_validation_makes_no_requests(local):
    at = app()
    at.button(key="validate").click().run()
    assert not at.exception and not at.error and not local["requests"]
    assert at.session_state["base_claim"] == load_demo(0)
    assert not at.checkbox[0].value
    assert at.text_area(key=field_key(at, "history")).value == "null"
    assert any("No model request" in e.value for e in at.success)


@pytest.mark.parametrize("kind", ["description", "threshold", "invalid_history", "load"])
def test_input_and_configuration_edits_clear_previous_results(local, kind):
    at = app(2)
    at.button(key="run").click().run()
    before = list(local["requests"])
    if kind == "description":
        at.text_area(key=field_key(at, "description")).set_value("A different account.").run()
    elif kind == "threshold":
        at.number_input(key="threshold").set_value(5).run()
    elif kind == "invalid_history":
        at.text_area(key=field_key(at, "history")).set_value("{invalid").run()
    else:
        at.selectbox(key="case_picker").select(3).run()
        at.button(key="load_case").click().run()
    no_result(at)
    assert local["requests"] == before


@pytest.mark.parametrize(
    "field,value",
    [
        ("incident_date", "private-invalid-date"),
        ("claim_id", ""),
        ("delay", "1.5"),
        ("history", '{"private-unknown-property": "secret-value"}'),
    ],
)
def test_invalid_fields_block_inference_and_do_not_echo_values(local, field, value):
    at = app(2)
    collection = at.text_area if field == "history" else at.text_input
    collection(key=field_key(at, field)).set_value(value).run()
    assert at.error and at.button(key="run").disabled
    assert not local["requests"] and not at.exception
    notices = str([e.value for e in at.error] + [e.value for e in at.text])
    assert "private-invalid-date" not in notices and "secret-value" not in notices
    assert "private-unknown-property" not in notices


def test_document_editor_changes_the_actual_claim_and_provenance(local):
    local["number"] = 4
    at = app(4)
    at.session_state[field_key(at, "documents")] = {
        "edited_rows": {3: {"quality": "adequate"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    at.run()
    at.button(key="run").click().run()
    saved = assessment(at)
    assert saved.claim.documents_submitted[3].quality == "adequate"
    assert not saved.run.policy_result.missing_information
    changed = [p for p in saved.claim.provenance if p.field_pointer == "/documents_submitted"]
    assert len(changed) == 1 and changed[0].origin == "user_provided"
    assert not any(
        p.field_pointer.startswith("/documents_submitted/") for p in saved.claim.provenance
    )


def test_threshold_override_does_not_edit_environment(local):
    local["number"] = 4
    before = Path(".env").read_bytes()
    at = app(4)
    at.number_input(key="threshold").set_value(5).run()
    at.button(key="run").click().run()
    saved = assessment(at)
    assert saved.run.output.metadata.policy.repeated_claims_threshold == 5
    assert not any(f.code == "repeated_claims" for f in saved.run.policy_result.risk_flags)
    assert Path(".env").read_bytes() == before


def test_downloads_match_assessed_snapshot_and_rerenders_do_not_call_model(local, monkeypatch):
    downloads = {}
    real_download = st.download_button
    real_json = st.json

    def check_json(body, **kwargs):
        # st.json treats strings as serialized JSON; raw narrative must use plain text.
        assert not isinstance(body, str)
        return real_json(body, **kwargs)

    def capture(label, data, **kwargs):
        downloads[kwargs["key"]] = data
        return real_download(label, data, **kwargs)

    monkeypatch.setattr(st, "download_button", capture)
    monkeypatch.setattr(st, "json", check_json)
    at = app(2)
    at.button(key="run").click().run()
    saved = assessment(at)
    before = list(local["requests"])
    assert TriageOutput.model_validate_json(downloads["download_result"]) == saved.run.output
    assert json.loads(downloads["download_input"]) == saved.claim.model_dump(mode="json")
    assert SECRET not in json.dumps(downloads)
    at.selectbox(key=f"references_{saved.run.output.metadata.run_id}").select("/reasoning").run()
    at.button(key="validate").click().run()
    at.run()  # A download's rerun uses this same execution path, without inference.
    assert local["requests"] == before and assessment(at).run == saved.run
    assert any("EXC-02" in m.value for m in at.markdown)


@pytest.mark.parametrize("failure", ["offline", "generation"])
def test_recoverable_failures_are_visible_degraded_results(local, failure):
    def fault(request):
        if failure == "offline":
            raise httpx.ConnectError("private", request=request)
        if request.url.path == "/api/chat":
            return httpx.Response(503, text=SECRET)

    local["fault"] = fault
    at = app(2)
    at.button(key="run").click().run()
    assert not at.exception and not at.error
    saved = assessment(at)
    assert saved.run.output.metadata.processing_status == "degraded"
    assert saved.run.output.confidence_score == 1
    assert any("Degraded" in e.value for e in at.warning)
    assert saved.run.output.metadata.provider_requests == (0 if failure == "offline" else 2)
    assert len(at.get("download_button")) == 2
    assert SECRET not in str(at)


@pytest.mark.parametrize("failure", ["missing_model", "authentication", "unexpected"])
def test_hard_failures_do_not_keep_an_old_result_or_expose_secrets(local, monkeypatch, failure):
    at = app(2)
    at.button(key="run").click().run()
    assert assessment(at)
    if failure == "unexpected":

        async def fail(*args):
            raise RuntimeError(SECRET)

        monkeypatch.setattr(ui, "assess_local", fail)
    else:

        def fault(request):
            if failure == "missing_model" and request.url.path == "/api/tags":
                return httpx.Response(200, json={"models": []})
            if failure == "authentication" and request.url.path == "/api/chat":
                return httpx.Response(401, text=SECRET)

        local["fault"] = fault
    at.button(key="run").click().run()
    no_result(at)
    assert at.error and SECRET not in str(at)


def test_remote_provider_configuration_is_blocked_before_requests(local, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    at = app(2)
    assert at.button(key="run").disabled and not local["requests"]
    assert any("LLM_PROVIDER=ollama" in e.value for e in at.error)


def test_sessions_do_not_share_claims_or_results(local):
    first = app(2)
    first.button(key="run").click().run()
    second = app()
    no_result(second)
    assert second.session_state["base_claim"].claim_id == "NEW-CLAIM"
    assert assessment(first).claim.claim_id == "SYN-CASE-002"


def test_new_unknown_inventory_can_be_edited_without_phantom_documents(local):
    at = app()
    at.checkbox[0].check().run()
    assert not at.exception and not at.error
    # Known empty and unknown inventory are distinct; no document is invented.
    at.button(key="validate").click().run()
    assert not local["requests"]


def test_added_document_has_stable_observation_id_and_unknown_is_not_empty(local, monkeypatch):
    captured = []
    real_edit = ui.edited_claim

    def capture(base, payload):
        claim = real_edit(base, payload)
        captured.append(claim)
        return claim

    monkeypatch.setattr(ui, "edited_claim", capture)
    at = app()
    assert captured[-1].documents_submitted is None
    at.checkbox[0].check().run()
    assert captured[-1].documents_submitted == ()
    at.session_state[field_key(at, "documents")] = {
        "edited_rows": {},
        "added_rows": [{"document_type": "claim_form", "status": "submitted"}],
        "deleted_rows": [],
    }
    at.run()
    assert not at.exception and not at.error
    document = captured[-1].documents_submitted[0]
    assert document.document_id == "UI-DOC-001" and document.document_type == "claim_form"
    assert document.quality == "not_assessed" and document.subject == "unknown"
    at.run()
    assert captured[-1].documents_submitted[0] == document and not local["requests"]


def test_edited_sections_retain_unchanged_fixture_provenance():
    base = load_demo(1)
    payload = base.model_dump(mode="json", exclude={"provenance"})
    assert edited_claim(base, payload) == base
    payload["claim_description"] = "User-edited incident."
    changed = edited_claim(base, payload)
    assert [p for p in changed.provenance if p.field_pointer == "/claim_description"][
        0
    ].origin == "user_provided"
    assert [
        p for p in changed.provenance if p.field_pointer.startswith("/documents_submitted/")
    ] == [p for p in base.provenance if p.field_pointer.startswith("/documents_submitted/")]


@pytest.mark.parametrize(
    "raw,code", [("{", "invalid_history_json"), ("x" * (MAX_INPUT_BYTES + 1), "input_too_large")]
)
def test_history_is_bounded_and_errors_are_safe(raw, code):
    with pytest.raises(UIError) as exc:
        parse_history(raw)
    assert str(exc.value) == code


def test_signature_tracks_relevant_settings_and_ignores_unused_secret():
    claim = load_demo(1)
    settings = Settings(_env_file=None, llm_provider="ollama", model_name="qwen3:8b")
    signature = assessment_signature(claim, settings)
    assert signature != assessment_signature(
        claim, settings.model_copy(update={"max_corrections": 0})
    )
    assert signature == assessment_signature(
        claim, settings.model_copy(update={"openai_api_key": "unused"})
    )


def test_local_boundary_rejects_remote_even_when_called_without_ui():
    settings = Settings(_env_file=None, llm_provider="openai", model_name="unused")
    with pytest.raises(UIError, match="local_provider_required"):
        asyncio.run(assess_local(load_demo(0), settings))


def test_provenance_survives_a_streamlit_module_reload():
    class EarlierRecord(BaseModel):
        field_pointer: str
        origin: str
        source_reference: str | None
        note: str | None

    base = load_demo(3)
    stored = base.model_copy(
        update={"provenance": tuple(EarlierRecord(**p.model_dump()) for p in base.provenance)}
    )
    payload = base.model_dump(mode="json", exclude={"provenance"})
    assert edited_claim(stored, payload) == base
