"""Guest resume analysis: limited, temporary, and tied to an anonymous browser.

Abuse prevention:
- A guest token (random, HttpOnly cookie) allows a few submissions per day.
- A hashed client address allows a larger number per day, so clearing cookies does not reset
  the per-browser quota on its own.
- Submitted text is deleted after GUEST_ANALYSIS_LIMITS["retention_hours"] by
  `purge_expired_data --execute`.

No analysis result is produced yet: rows stay `queued` until the analysis engine exists.
Nothing is fabricated here. The quota check runs in a transaction and is best-effort under
heavy concurrency; the per-address and per-browser throttle scopes also apply.
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import Throttled

from apps.analysis.models import GuestAnalysis

GUEST_TOKEN_COOKIE = "guest_token"  # noqa: S105 - cookie name, not a credential


class GuestQuotaExceeded(Throttled):
    default_detail = "Guest analysis limit reached for today. Create a free account to continue."


def _digest(value: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()


def hash_guest_token(token: str) -> str:
    return _digest(f"guest-token:{token}")


def hash_client_address(ip: str | None) -> str:
    return _digest(f"client-ip:{ip}") if ip else ""


def retention_delta() -> timedelta:
    return timedelta(hours=settings.GUEST_ANALYSIS_LIMITS["retention_hours"])


@transaction.atomic
def create_guest_analysis(
    *, token_hash: str, ip_hash: str, resume_text: str, now: datetime | None = None
) -> GuestAnalysis:
    limits = settings.GUEST_ANALYSIS_LIMITS
    current = now or timezone.now()
    window_start = current - timedelta(days=1)

    recent = GuestAnalysis.objects.filter(created_at__gte=window_start)
    if recent.filter(token_hash=token_hash).count() >= limits["per_token_per_day"]:
        raise GuestQuotaExceeded()
    if ip_hash and recent.filter(ip_hash=ip_hash).count() >= limits["per_ip_per_day"]:
        raise GuestQuotaExceeded()

    return GuestAnalysis.objects.create(
        token_hash=token_hash,
        ip_hash=ip_hash,
        resume_text=resume_text,
        expires_at=current + retention_delta(),
    )
