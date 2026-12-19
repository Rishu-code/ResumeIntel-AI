import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings

from ai.config import AIConfig, get_ai_config
from ai.llm import build_chat_model
from config import celery_app
from core.tasks import ping


def test_celery_app_is_configured_from_django_settings() -> None:
    assert celery_app.conf.broker_url
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.worker_prefetch_multiplier == 1


def test_ping_task_round_trip_runs_eagerly_in_tests() -> None:
    # Test settings set CELERY_TASK_ALWAYS_EAGER, so no worker process is needed here.
    assert ping.delay().get(timeout=5) == "pong"


def test_ping_task_is_registered_under_stable_name() -> None:
    assert "core.tasks.ping" in celery_app.tasks


@override_settings(GEMINI_API_KEY=None)
def test_chat_model_requires_api_key() -> None:
    with pytest.raises(ImproperlyConfigured, match="GEMINI_API_KEY"):
        build_chat_model()


def test_ai_config_reports_missing_key_without_exposing_it() -> None:
    config = AIConfig(gemini_model="gemini-2.5-flash", embedding_model="m")
    assert config.gemini_configured is False


def test_ai_config_reads_django_settings() -> None:
    with override_settings(GEMINI_API_KEY="k" * 10, GEMINI_MODEL="gemini-2.5-flash"):
        config = get_ai_config()
    assert config.gemini_configured is True
    assert "k" * 10 not in repr(config)  # SecretStr keeps the value out of reprs
