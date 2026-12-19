"""AI runtime configuration, validated with Pydantic."""

from __future__ import annotations

from django.conf import settings
from pydantic import BaseModel, ConfigDict, Field, SecretStr


class AIConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(min_length=1)
    embedding_model: str = Field(min_length=1)
    langsmith_tracing: bool = False

    @property
    def gemini_configured(self) -> bool:
        return self.gemini_api_key is not None and bool(self.gemini_api_key.get_secret_value())


def get_ai_config() -> AIConfig:
    """Build the AI config from Django settings (which were validated from the environment)."""
    key = settings.GEMINI_API_KEY
    return AIConfig(
        gemini_api_key=SecretStr(key) if key else None,
        gemini_model=settings.GEMINI_MODEL,
        embedding_model=settings.EMBEDDING_MODEL,
        langsmith_tracing=bool(getattr(settings, "LANGSMITH_TRACING", False)),
    )
