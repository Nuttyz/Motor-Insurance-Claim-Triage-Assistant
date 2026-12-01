"""Configuration boundaries and diagnostics must work without exposing secrets."""

import json

import pytest
from pydantic import ValidationError

from claim_triage.cli import main
from claim_triage.config import Settings


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
        monkeypatch.delenv(name.lower(), raising=False)


def test_local_setup_runs_without_credentials(capsys):
    assert main(["check-setup"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["local_setup_valid"] is True
    assert report["missing_api_settings"] == ["OPENAI_API_KEY", "MODEL_NAME"]
    assert report["api_access_verified"] is False
    assert main(["check-setup", "--require-api-config"]) == 2


def test_env_file_loads_and_environment_overrides_it(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("REPEATED_CLAIMS_THRESHOLD=4\n", encoding="utf-8")
    assert Settings().repeated_claims_threshold == 4
    monkeypatch.setenv("REPEATED_CLAIMS_THRESHOLD", "5")
    assert Settings().repeated_claims_threshold == 5


@pytest.mark.parametrize("invalid", ["0", "-1", "3.5", "not-a-number"])
def test_invalid_threshold_is_rejected(monkeypatch, invalid):
    monkeypatch.setenv("REPEATED_CLAIMS_THRESHOLD", invalid)
    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize("invalid", ["0", "-1", "nan", "inf"])
def test_invalid_request_timeout_is_rejected(monkeypatch, invalid):
    monkeypatch.setenv("REQUEST_TIMEOUT_SECONDS", invalid)
    with pytest.raises(ValidationError):
        Settings()


def test_timeout_budget_error_does_not_expose_key(monkeypatch, capsys):
    secret = "synthetic-secret-for-redaction-test"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    monkeypatch.setenv("REQUEST_TIMEOUT_SECONDS", "61")
    with pytest.raises(ValidationError) as exc:
        Settings()
    assert secret not in str(exc.value)
    assert main(["check-setup"]) == 2
    assert secret not in capsys.readouterr().out


def test_configured_key_is_never_in_diagnostics(monkeypatch, capsys):
    secret = "synthetic-secret-for-redaction-test"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    monkeypatch.setenv("MODEL_NAME", "synthetic-model-id")
    assert main(["check-setup", "--require-api-config"]) == 0
    output = capsys.readouterr().out
    assert secret not in output
    assert json.loads(output)["api_access_verified"] is False
