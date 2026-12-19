from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

LIVE_URL = "/api/v1/health/live/"
READY_URL = "/api/v1/health/ready/"


@pytest.fixture
def client() -> APIClient:
    return APIClient()


def test_liveness_returns_ok_without_dependencies(client: APIClient) -> None:
    with patch("apps.health.views.readiness") as readiness:
        response = client.get(LIVE_URL)
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "resumeintel-backend",
        "version": "0.1.0",
    }
    readiness.assert_not_called()


def test_unversioned_healthz_alias(client: APIClient) -> None:
    response = client.get("/healthz/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.django_db
def test_readiness_ok_when_all_dependencies_answer(client: APIClient) -> None:
    with patch(
        "apps.health.services.check_redis",
        return_value={"status": "ok", "latency_ms": 1.0, "error": None},
    ):
        response = client.get(READY_URL)
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "ok"
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["redis"]["status"] == "ok"


def test_readiness_degraded_when_only_redis_fails(client: APIClient) -> None:
    redis_down = {"status": "error", "latency_ms": None, "error": "ConnectionError"}
    database_ok = {"status": "ok", "latency_ms": 0.5, "error": None}
    with (
        patch("apps.health.services.check_database", return_value=database_ok),
        patch("apps.health.services.check_redis", return_value=redis_down),
    ):
        response = client.get(READY_URL)
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"


def test_readiness_down_returns_503_when_database_fails(client: APIClient) -> None:
    db_down = {"status": "error", "latency_ms": None, "error": "OperationalError"}
    redis_ok = {"status": "ok", "latency_ms": 0.5, "error": None}
    with (
        patch("apps.health.services.check_database", return_value=db_down),
        patch("apps.health.services.check_redis", return_value=redis_ok),
    ):
        response = client.get(READY_URL)
    assert response.status_code == 503
    assert response.json()["status"] == "down"


def test_readiness_never_leaks_raw_error_messages(client: APIClient) -> None:
    secret_message = "password=hunter2 host=10.0.0.5"
    fake_client = patch("apps.health.services.Redis").start()
    try:
        fake_client.from_url.return_value.ping.side_effect = RuntimeError(secret_message)
        with patch(
            "apps.health.services.check_database",
            return_value={"status": "ok", "latency_ms": 1.0, "error": None},
        ):
            response = client.get(READY_URL)
    finally:
        patch.stopall()
    body = response.json()
    assert body["checks"]["redis"] == {
        "status": "error",
        "latency_ms": None,
        "error": "RuntimeError",
    }
    assert secret_message not in response.content.decode()


def test_schema_is_generated(client: APIClient) -> None:
    response = client.get("/api/v1/schema/")
    assert response.status_code == 200
    assert "/api/v1/health/live/" in response.content.decode()
