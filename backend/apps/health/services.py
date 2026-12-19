"""Dependency checks used by the readiness endpoint.

Each check returns a plain dict so the view can serialize it directly. Errors are reported
by exception type only; raw messages can contain hostnames or credentials.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Literal

from django.conf import settings
from django.db import connection
from redis import Redis

logger = logging.getLogger("apps.health")

CheckStatus = Literal["ok", "error"]
OverallStatus = Literal["ok", "degraded", "down"]

REDIS_TIMEOUT_SECONDS = 1.0


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 2)


def check_database() -> dict[str, Any]:
    started = time.perf_counter()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception as exc:  # any driver error means the database is not usable
        logger.warning("Database readiness check failed: %s", type(exc).__name__)
        return {"status": "error", "latency_ms": None, "error": type(exc).__name__}
    return {"status": "ok", "latency_ms": _elapsed_ms(started), "error": None}


def check_redis() -> dict[str, Any]:
    started = time.perf_counter()
    client = Redis.from_url(
        settings.CELERY_BROKER_URL,
        socket_connect_timeout=REDIS_TIMEOUT_SECONDS,
        socket_timeout=REDIS_TIMEOUT_SECONDS,
    )
    try:
        client.ping()
    except Exception as exc:  # redis-py raises several error types; all mean "not reachable"
        logger.warning("Redis readiness check failed: %s", type(exc).__name__)
        return {"status": "error", "latency_ms": None, "error": type(exc).__name__}
    finally:
        client.close()
    return {"status": "ok", "latency_ms": _elapsed_ms(started), "error": None}


def readiness() -> dict[str, Any]:
    """Aggregate status.

    - ok: every dependency answers.
    - down: PostgreSQL is unreachable (the API cannot serve data).
    - degraded: only Redis is unreachable (requests work, background jobs do not).
    """
    database = check_database()
    redis = check_redis()

    overall: OverallStatus
    if database["status"] == "error":
        overall = "down"
    elif redis["status"] == "error":
        overall = "degraded"
    else:
        overall = "ok"

    return {
        "status": overall,
        "checks": {"database": database, "redis": redis},
    }
