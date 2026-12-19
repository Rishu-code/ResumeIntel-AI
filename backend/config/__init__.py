"""ResumeIntel AI Django project package.

The Celery app is imported here so `@shared_task` decorators bind to it whenever Django starts.
"""

from .celery import app as celery_app

__all__ = ("celery_app",)
