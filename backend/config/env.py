"""Environment variable validation.

All configuration comes from environment variables (or the project-root `.env` file
in local development). Values are validated once, at startup, so a misconfigured
deployment fails immediately with a readable message instead of failing later.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/config/env.py -> project root is two levels above backend/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEV_SECRET_KEY_MARKER = "insecure-dev-only"  # noqa: S105 - marker text, not a credential
MIN_PRODUCTION_SECRET_KEY_LENGTH = 50


class EnvSettings(BaseSettings):
    """Typed view of every environment variable the backend reads."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # Runtime
    DJANGO_ENV: Literal["development", "test", "production"] = "development"
    DJANGO_SECRET_KEY: SecretStr = SecretStr(f"{DEV_SECRET_KEY_MARKER}-change-me")
    DJANGO_DEBUG: bool = False
    DJANGO_ALLOWED_HOSTS: str = "localhost,127.0.0.1,backend"
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    API_DOCS_ENABLED: bool = False

    # CORS / CSRF (comma-separated origins)
    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # PostgreSQL
    POSTGRES_DB: str = "resumeintel"
    POSTGRES_USER: str = "resumeintel"
    POSTGRES_PASSWORD: SecretStr = SecretStr("resumeintel")
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = Field(default=5432, ge=1, le=65535)

    # GitHub profile analyzer: optional server token for public read access (higher rate limit).
    # It never grants private data and is never a user's own token.
    GITHUB_API_TOKEN: SecretStr = SecretStr("")

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_TASK_ALWAYS_EAGER: bool = False

    # Production security toggles
    SECURE_SSL_REDIRECT: bool = False
    SECURE_HSTS_SECONDS: int = Field(default=0, ge=0)

    # Email. Development prints messages to the console; production must use SMTP.
    EMAIL_BACKEND: str = "django.core.mail.backends.console.EmailBackend"
    EMAIL_HOST: str = "localhost"
    EMAIL_PORT: int = Field(default=587, ge=1, le=65535)
    EMAIL_HOST_USER: str = ""
    EMAIL_HOST_PASSWORD: SecretStr | None = None
    EMAIL_USE_TLS: bool = True
    DEFAULT_FROM_EMAIL: str = "ResumeIntel AI <no-reply@localhost>"
    # Where emailed links point (verification, password reset) and where Google sends users back.
    FRONTEND_BASE_URL: str = "http://localhost:3000"

    # Google OAuth. Optional: the Google endpoints answer 503 until both values are set.
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: SecretStr | None = None
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback/"

    # Resume uploads. Files are stored outside the static and media roots and are never served
    # directly. The default is a folder under the project root that is git-ignored.
    RESUME_UPLOAD_ROOT: str = ""
    RESUME_MAX_UPLOAD_BYTES: int = Field(default=5 * 1024 * 1024, ge=1024)
    RESUME_MAX_PAGES: int = Field(default=40, ge=1, le=200)
    RESUME_REPORT_ROOT: str = ""
    RESUME_OCR_ENABLED: bool = False
    RESUME_NLP_ENABLED: bool = True
    SPACY_MODEL: str = "en_core_web_sm"

    # AI (all optional until AI features are enabled)
    GEMINI_API_KEY: SecretStr | None = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: SecretStr | None = None
    LANGSMITH_PROJECT: str = "resumeintel-ai"

    @property
    def allowed_hosts(self) -> list[str]:
        return _split_csv(self.DJANGO_ALLOWED_HOSTS)

    @property
    def cors_allowed_origins(self) -> list[str]:
        return _split_csv(self.CORS_ALLOWED_ORIGINS)

    @model_validator(mode="after")
    def _check_production_safety(self) -> EnvSettings:
        if self.DJANGO_ENV != "production":
            return self

        problems: list[str] = []
        secret = self.DJANGO_SECRET_KEY.get_secret_value()
        if DEV_SECRET_KEY_MARKER in secret or len(secret) < MIN_PRODUCTION_SECRET_KEY_LENGTH:
            problems.append(
                f"DJANGO_SECRET_KEY must be set and at least "
                f"{MIN_PRODUCTION_SECRET_KEY_LENGTH} characters in production"
            )
        if self.DJANGO_DEBUG:
            problems.append("DJANGO_DEBUG must be false in production")
        if "*" in self.allowed_hosts:
            problems.append("DJANGO_ALLOWED_HOSTS must not contain '*' in production")
        if self.API_DOCS_ENABLED:
            problems.append("API_DOCS_ENABLED must be false in production")
        if self.EMAIL_BACKEND.endswith("console.EmailBackend"):
            problems.append("EMAIL_BACKEND must be SMTP (or another real backend) in production")
        if problems:
            raise ValueError("; ".join(problems))
        return self


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_env() -> EnvSettings:
    """Return validated settings. Cached so the environment is parsed once per process."""
    return EnvSettings()
