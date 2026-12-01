"""Validated configuration shared by future CLI, service, and UI components."""

from typing import Literal, Self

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

    llm_provider: Literal["openai"] = "openai"
    openai_api_key: SecretStr = Field(default_factory=lambda: SecretStr(""))
    model_name: str = ""
    repeated_claims_threshold: int = Field(default=3, gt=0)
    request_timeout_seconds: float = Field(default=20, gt=0, allow_inf_nan=False)
    total_timeout_seconds: float = Field(default=60, gt=0, allow_inf_nan=False)
    max_retries: int = Field(default=1, ge=0, le=1)

    @model_validator(mode="after")
    def validate_timeout_budget(self) -> Self:
        if self.total_timeout_seconds < self.request_timeout_seconds:
            raise ValueError("TOTAL_TIMEOUT_SECONDS must be at least REQUEST_TIMEOUT_SECONDS")
        return self

    def missing_api_settings(self) -> list[str]:
        """Return missing setting names without exposing credential values."""
        missing = []
        if not self.openai_api_key.get_secret_value().strip():
            missing.append("OPENAI_API_KEY")
        if not self.model_name:
            missing.append("MODEL_NAME")
        return missing
