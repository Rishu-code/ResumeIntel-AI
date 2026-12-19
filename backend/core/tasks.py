"""Core Celery tasks. Kept deliberately small; real work lives in each app's tasks.py."""

from celery import shared_task


@shared_task(name="core.tasks.ping")
def ping() -> str:
    """Round-trip check used to verify that a worker is consuming the Redis queue."""
    return "pong"
