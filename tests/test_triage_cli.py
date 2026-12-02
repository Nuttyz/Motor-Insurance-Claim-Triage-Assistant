"""Full CLI boundary with synthetic local HTTP; these tests are not live model evidence."""

import json
from pathlib import Path

import httpx
import pytest
from test_ollama import local_harness

from claim_triage import triage_cli
from claim_triage.cli import main
from claim_triage.config import Settings
from claim_triage.schemas import OUTPUT_HEADINGS, TriageOutput
from claim_triage.triage_cli import CliRunArtifact

ROOT = Path(__file__).parents[1]
SECRET = "synthetic-unused-secret-for-cli-tests"


@pytest.fixture
def local(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    (tmp_path / ".env").write_text(
        f"LLM_PROVIDER=ollama\nMODEL_NAME=qwen3:8b\nOPENAI_API_KEY={SECRET}\n"
    )
    state = {"number": 2, "requests": [], "fault": None}
    real_client = httpx.AsyncClient

    async def handler(request):
        assert request.url.host == "127.0.0.1" and "authorization" not in request.headers
        assert SECRET not in request.content.decode()
        state["requests"].append(request.url.path)
        if state["fault"]:
            response = state["fault"](request)
            if response is not None:
                return response
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "synthetic-ollama"})
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "qwen3:8b",
                            "digest": "a" * 64,
                            "size": 100,
                            "details": {"quantization_level": "synthetic"},
                        }
                    ]
                },
            )
        return await local_harness(state["number"])(request)

    def client(*args, **kwargs):
        assert kwargs["trust_env"] is False and kwargs["follow_redirects"] is False
        return real_client(*args, **kwargs, transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return state


def command(number=2, *options):
    return ["triage", "--case", str(ROOT / f"data/cases/case_{number}.json"), *map(str, options)]


@pytest.mark.parametrize("number", range(1, 6))
def test_cli_real_service_local_http_json_and_round_trip_exports(local, tmp_path, capsys, number):
    local["number"] = number
    output = tmp_path / "nested/result.json"
    audit = tmp_path / "nested/run.json"
    assert (
        main(command(number, "--format", "json", "--output", output, "--audit-output", audit)) == 0
    )
    streams = capsys.readouterr()
    result = TriageOutput.model_validate_json(streams.out)
    artifact = CliRunArtifact.model_validate_json(audit.read_text())
    assert TriageOutput.model_validate_json(output.read_text()) == artifact.run.output == result
    assert artifact.claim.claim_id == f"SYN-CASE-00{number}"
    assert artifact.local_runtime.model_digest == "a" * 64
    assert artifact.run.calls[0].response_schema_sha256 is not None
    assert result.metadata.provider == "ollama" and result.metadata.human_review_required
    assert result.metadata.provider_requests == 2
    assert local["requests"] == ["/api/version", "/api/tags", "/api/chat", "/api/chat"]
    assert streams.err == ""
    assert SECRET not in audit.read_text() + output.read_text() + streams.out
    assert output.stat().st_mode & 0o777 == 0o600
    assert not list(output.parent.glob(".claim-triage-*"))


def test_readable_headings_confidence_and_theft_remark(local, tmp_path, capsys):
    local["number"] = 3
    assert main(command(3)) == 0
    text = capsys.readouterr().out
    positions = [text.index(heading + ":") for _, heading in OUTPUT_HEADINGS]
    assert positions == sorted(positions)
    assert "human claim officer" in text and "Confidence Rationale:" in text
    assert "photo requirement is skipped" in text
    assert list(tmp_path.iterdir()) == [tmp_path / ".env"]


def test_threshold_override_applies_to_real_rules_and_audit(local, tmp_path, capsys):
    local["number"] = 4
    before = (tmp_path / ".env").read_bytes()
    assert (
        main(
            command(
                4,
                "--format",
                "json",
                "--repeated-claims-threshold",
                5,
                "--audit-output",
                tmp_path / "override.json",
            )
        )
        == 0
    )
    capsys.readouterr()
    artifact = CliRunArtifact.model_validate_json((tmp_path / "override.json").read_text())
    assert artifact.run.output.metadata.policy.repeated_claims_threshold == 5
    assert artifact.run.output.metadata.prior_claims_12m == 4
    assert not any(f.code == "repeated_claims" for f in artifact.run.policy_result.risk_flags)
    assert (tmp_path / ".env").read_bytes() == before


@pytest.mark.parametrize(
    "contents,code",
    [("{", "invalid_claim"), ("{}", "invalid_claim"), (" " * 1_048_577, "input_too_large")],
)
def test_bad_input_prevents_all_requests(local, tmp_path, capsys, contents, code):
    file = tmp_path / "bad.json"
    file.write_text(contents)
    assert main(["triage", "--case", str(file), "--output", str(tmp_path / "out.json")]) == 2
    streams = capsys.readouterr()
    assert json.loads(streams.err)["error"] == code and streams.out == ""
    assert not local["requests"] and not (tmp_path / "out.json").exists()


def test_missing_input_is_safe(local, tmp_path, capsys):
    assert main(["triage", "--case", str(tmp_path / "missing.json")]) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "input_unreadable"
    assert not local["requests"]


@pytest.mark.parametrize(
    "config,code",
    [
        ("LLM_PROVIDER=openai\nMODEL_NAME=remote\n", "local_provider_required"),
        ("LLM_PROVIDER=ollama\nMODEL_NAME=\n", "missing_model"),
        (
            "LLM_PROVIDER=ollama\nMODEL_NAME=qwen3:8b\nTOTAL_TIMEOUT_SECONDS=-1\n",
            "invalid_configuration",
        ),
    ],
)
def test_invalid_or_remote_configuration_never_calls_provider(
    local, tmp_path, capsys, config, code
):
    config_path = tmp_path / "selected.env"
    config_path.write_text(config + f"OPENAI_API_KEY={SECRET}\n")
    assert main(command(2, "--env-file", config_path)) == 2
    streams = capsys.readouterr()
    assert json.loads(streams.err)["error"] == code and SECRET not in streams.err
    assert not local["requests"]


@pytest.mark.parametrize("kind", ["existing", "same", "input", "env", "bad_parent", "symlink"])
def test_invalid_destinations_fail_before_inference(local, tmp_path, capsys, kind):
    output = tmp_path / "result.json"
    options = ["--output", output]
    if kind == "existing":
        output.write_text("keep this")
    elif kind == "same":
        options += ["--audit-output", output]
    elif kind == "input":
        options = ["--output", ROOT / "data/cases/case_2.json"]
    elif kind == "env":
        options = ["--output", tmp_path / ".env"]
    elif kind == "bad_parent":
        (tmp_path / "file").write_text("not a directory")
        options = ["--output", tmp_path / "file/result.json"]
    else:
        output.symlink_to(tmp_path / "does-not-exist.json")
    before = (ROOT / "data/cases/case_2.json").read_bytes()
    assert main(command(2, *options)) == 4
    assert json.loads(capsys.readouterr().err)["error"] == "export_destination_invalid"
    assert not local["requests"]
    assert (ROOT / "data/cases/case_2.json").read_bytes() == before
    if kind == "existing":
        assert output.read_text() == "keep this"


@pytest.mark.parametrize(
    "kind,code",
    [
        ("offline", "local_runtime_unavailable"),
        ("absent", "local_model_not_found"),
        ("invalid", "invalid_local_runtime_response"),
        ("redirect", "local_runtime_http_error"),
        ("incomplete", "incomplete_response"),
        ("bad_json", "invalid_structured_output"),
        ("server", "local_provider_http_error"),
    ],
)
def test_local_failures_are_failed_or_explicitly_degraded(local, tmp_path, capsys, kind, code):
    def fault(request):
        if kind == "offline":
            raise httpx.ConnectError(SECRET, request=request)
        if request.url.path == "/api/tags":
            if kind == "absent":
                return httpx.Response(200, json={"models": []})
            if kind == "invalid":
                return httpx.Response(200, text=SECRET)
            if kind == "redirect":
                return httpx.Response(302, headers={"location": "https://synthetic.invalid"})
        if request.url.path == "/api/chat":
            if kind == "incomplete":
                return httpx.Response(200, json={"done": False})
            if kind == "bad_json":
                return httpx.Response(
                    200,
                    json={
                        "done": True,
                        "done_reason": "stop",
                        "model": "qwen3:8b",
                        "message": {"role": "assistant", "content": SECRET},
                    },
                )
            if kind == "server":
                return httpx.Response(500, text=SECRET)
        return None

    local["fault"] = fault
    output, audit = tmp_path / "out.json", tmp_path / "audit.json"
    degraded = kind in {"offline", "incomplete", "bad_json", "server"}
    assert main(command(2, "--output", output, "--audit-output", audit)) == (5 if degraded else 3)
    streams = capsys.readouterr()
    assert SECRET not in streams.err + streams.out
    if degraded:
        assert json.loads(streams.err)["fallback_reason"].endswith(code)
        result = TriageOutput.model_validate_json(output.read_text())
        assert result.metadata.processing_status == "degraded" and result.confidence_score == 1
        assert result.metadata.generation_mode == "deterministic_fallback"
        assert "DEGRADED RESULT" in streams.out
        assert CliRunArtifact.model_validate_json(audit.read_text()).run.interpreted_facts is None
    else:
        assert json.loads(streams.err)["error"] == code and not streams.out
        assert not output.exists() and not audit.exists()


def test_export_race_does_not_overwrite_or_leave_partial_export_set(
    local, tmp_path, monkeypatch, capsys
):
    output, audit = tmp_path / "out.json", tmp_path / "audit.json"
    link = triage_cli.os.link

    def racing_link(source, destination):
        if destination == audit:
            audit.write_text("another process created this")
        return link(source, destination)

    monkeypatch.setattr(triage_cli.os, "link", racing_link)
    assert main(command(2, "--output", output, "--audit-output", audit)) == 4
    streams = capsys.readouterr()
    error = json.loads(streams.err)
    assert error["error"] == "export_failed" and error["model_completed"]
    assert not output.exists() and audit.read_text() == "another process created this"
    assert streams.out == "" and not list(tmp_path.glob(".claim-triage-*"))


def test_unknown_internal_errors_are_redacted(local, monkeypatch, capsys):
    async def broken(*args):
        raise RuntimeError(SECRET)

    monkeypatch.setattr(triage_cli, "_execute", broken)
    assert main(command()) == 3
    streams = capsys.readouterr()
    assert SECRET not in streams.err and not streams.out
    assert json.loads(streams.err)["error"] == "unexpected_local_failure"


def test_interrupt_has_a_distinct_exit_and_no_result_files(local, tmp_path, monkeypatch, capsys):
    async def interrupted(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(triage_cli, "_execute", interrupted)
    assert main(command(2, "--output", tmp_path / "interrupted.json")) == 130
    streams = capsys.readouterr()
    assert json.loads(streams.err)["error"] == "interrupted" and not streams.out
    assert not (tmp_path / "interrupted.json").exists()


def test_audit_rejects_an_unrelated_claim(local, tmp_path, capsys):
    assert main(command(2, "--audit-output", tmp_path / "audit.json")) == 0
    capsys.readouterr()
    data = json.loads((tmp_path / "audit.json").read_text())
    data["claim"]["claim_description"] = "Changed after inference."
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="identity must agree"):
        CliRunArtifact.model_validate(data)
