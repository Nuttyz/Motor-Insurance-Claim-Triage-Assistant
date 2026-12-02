"""Validated configuration shared by future CLI, service, and UI components."""

from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

HISTORY_WINDOW_MONTHS = 12
EXCLUDE_CURRENT_CLAIM = True


class Settings(BaseSettings):
    """Load local .env values, with environment variables taking precedence.

    Credentials are optional for offline work. Live commands must call
    missing_api_settings() before making a provider request.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
        str_strip_whitespace=True,
    )

    llm_provider: Literal["openai", "ollama"] = "openai"
    openai_api_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    model_name: str = ""
    repeated_claims_threshold: int = Field(default=3, gt=0)
    request_timeout_seconds: float = Field(default=20, gt=0, allow_inf_nan=False)
    total_timeout_seconds: float = Field(default=60, gt=0, allow_inf_nan=False)
    max_retries: int = Field(default=1, ge=0, le=1)
    max_corrections: int = Field(default=1, ge=0, le=1)
    max_output_tokens: int = Field(default=4096, gt=0)
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_context_length: int = Field(default=16384, ge=8192)
    ollama_think: bool = False

    @model_validator(mode="after")
    def validate_timeout_budget(self) -> Self:
        if self.total_timeout_seconds < self.request_timeout_seconds:
            raise ValueError("TOTAL_TIMEOUT_SECONDS must be at least REQUEST_TIMEOUT_SECONDS")
        url = urlsplit(self.ollama_base_url)
        if (
            url.scheme != "http"
            or url.hostname not in {"localhost", "127.0.0.1", "::1"}
            or url.username
            or url.password
            or url.query
            or url.fragment
            or url.path not in {"", "/"}
        ):
            raise ValueError("OLLAMA_BASE_URL must be a loopback HTTP address without credentials")
        if self.llm_provider == "ollama" and (
            self.model_name.endswith(":cloud") or self.model_name.endswith("-cloud")
        ):
            raise ValueError("Choose a downloaded local model, not a cloud model")
        return self

    def missing_api_settings(self) -> list[str]:
        """Return missing setting names without exposing credential values."""
        missing = []
        if self.llm_provider == "openai" and not self.openai_api_key.get_secret_value().strip():
            missing.append("OPENAI_API_KEY")
        if not self.model_name:
            missing.append("MODEL_NAME")
        return missing
