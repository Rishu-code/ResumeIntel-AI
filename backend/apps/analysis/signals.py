"""Deletes a stored report file when its row is deleted (account or analysis removal)."""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.analysis.models import ResumeReport


@receiver(post_delete, sender=ResumeReport, dispatch_uid="analysis.remove_report_file")
def remove_report_file(sender: type[ResumeReport], instance: ResumeReport, **kwargs: Any) -> None:
    if instance.file:
        instance.file.delete(save=False)
