"""Data retention. Windows come from settings.DATA_RETENTION; nothing is deleted without a run.

`purge_expired(dry_run=True)` reports what would be removed. The management command
`purge_expired_data` runs it; `--execute` is required to delete anything.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db.models import QuerySet
from django.utils import timezone


@dataclass(frozen=True)
class PurgeResult:
    name: str
    count: int


def _cutoff(days: int) -> object:
    return timezone.now() - timedelta(days=days)


def _targets() -> list[tuple[str, QuerySet]]:
    from apps.accounts.models import AuditLog
    from apps.analysis.models import AgentExecution, GuestAnalysis
    from apps.chatbot.models import ChatMessage
    from apps.notifications.models import Notification
    from apps.resumes.models import Resume

    retention = settings.DATA_RETENTION
    return [
        (
            "audit_log",
            AuditLog.objects.filter(created_at__lt=_cutoff(retention["audit_log_days"])),
        ),
        (
            "notifications_read",
            Notification.objects.filter(
                read_at__isnull=False,
                read_at__lt=_cutoff(retention["notification_days"]),
            ),
        ),
        (
            "chat_messages",
            ChatMessage.objects.filter(created_at__lt=_cutoff(retention["chat_message_days"])),
        ),
        (
            "agent_executions",
            AgentExecution.objects.filter(
                created_at__lt=_cutoff(retention["agent_execution_days"]),
            ),
        ),
        (
            "guest_analyses_expired",
            GuestAnalysis.objects.filter(expires_at__lt=timezone.now()),
        ),
        (
            "soft_deleted_resumes",
            Resume.all_objects.filter(
                deleted_at__isnull=False,
                deleted_at__lt=_cutoff(retention["deleted_resume_days"]),
            ),
        ),
    ]


def purge_expired(*, dry_run: bool = True) -> list[PurgeResult]:
    results: list[PurgeResult] = []
    for name, queryset in _targets():
        count = queryset.count()
        if not dry_run and count:
            queryset.delete()
        results.append(PurgeResult(name=name, count=count))
    return results
