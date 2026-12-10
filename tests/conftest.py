"""Shared pytest fixtures for the CLI and Streamlit integration tests."""

import httpx
import pytest
from provider_harness import SECRET, local_harness

from claim_triage.config import Settings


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
