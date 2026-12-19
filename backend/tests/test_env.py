import pytest
from pydantic import ValidationError

from config.env import EnvSettings


def _clear(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "DJANGO_ENV",
        "DJANGO_SECRET_KEY",
        "DJANGO_DEBUG",
        "DJANGO_ALLOWED_HOSTS",
        "API_DOCS_ENABLED",
        "POSTGRES_PORT",
        "LOG_LEVEL",
    ):
        monkeypatch.delenv(name, raising=False)


def test_defaults_load_without_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear(monkeypatch)
    settings = EnvSettings(_env_file=None)
    assert settings.DJANGO_ENV == "development"
    assert settings.allowed_hosts == ["localhost", "127.0.0.1", "backend"]
    assert settings.POSTGRES_PORT == 5432


def test_invalid_port_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("POSTGRES_PORT", "99999")
    with pytest.raises(ValidationError):
        EnvSettings(_env_file=None)


def test_invalid_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("LOG_LEVEL", "LOUD")
    with pytest.raises(ValidationError):
        EnvSettings(_env_file=None)


def test_production_rejects_default_secret_and_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("DJANGO_ENV", "production")
    monkeypatch.setenv("DJANGO_DEBUG", "true")
    with pytest.raises(ValidationError) as info:
        EnvSettings(_env_file=None)
    message = str(info.value)
    assert "DJANGO_SECRET_KEY" in message
    assert "DJANGO_DEBUG" in message


def test_production_accepts_strong_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("DJANGO_ENV", "production")
    monkeypatch.setenv("DJANGO_SECRET_KEY", "x" * 60)
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "api.example.com")
    monkeypatch.setenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
    settings = EnvSettings(_env_file=None)
    assert settings.allowed_hosts == ["api.example.com"]


def test_production_rejects_wildcard_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("DJANGO_ENV", "production")
    monkeypatch.setenv("DJANGO_SECRET_KEY", "x" * 60)
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "*")
    with pytest.raises(ValidationError, match="must not contain"):
        EnvSettings(_env_file=None)
