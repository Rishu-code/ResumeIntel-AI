"""Removes the stored file when its database row is deleted.

Django cascades deletes (for example when an account or a resume is removed) but does not delete the
files those rows point to. Without this, an account deletion would leave the resume on disk.
"""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.resumes.models import ResumeFile


@receiver(post_delete, sender=ResumeFile, dispatch_uid="resumes.remove_stored_file")
def remove_stored_file(sender: type[ResumeFile], instance: ResumeFile, **kwargs: Any) -> None:
    if instance.file:
        instance.file.delete(save=False)
