"""Test settings. Uses the same PostgreSQL + Redis services as development.

Celery runs tasks eagerly so tests do not need a worker process.
"""

from .base import *  # noqa: F403

DEBUG = False
# Tests do not run collectstatic, so WhiteNoise must not require STATIC_ROOT to exist.
WHITENOISE_AUTOREFRESH = True
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
API_DOCS_ENABLED = True
LOGGING["root"]["level"] = "WARNING"  # noqa: F405

# Throttle counters and other cache entries live in process memory, so test runs never share
# state with Redis or with each other.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
