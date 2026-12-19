"""Writes entries to the append-only audit log.

Metadata must never contain resume or message text.
"""

from __future__ import annotations

from typing import Any

from django.db.models import Model


def record(
    action: str,
    *,
    actor: Any | None = None,
    obj: Model | None = None,
    metadata: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> None:
    from apps.accounts.models import AuditLog

    AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        object_type=type(obj).__name__ if obj is not None else "",
        object_id=str(obj.pk) if obj is not None else "",
        metadata=metadata or {},
        ip_address=ip_address,
    )
