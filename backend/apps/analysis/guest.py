"""Guest resume analysis: limited, temporary, and tied to an anonymous browser.

Abuse prevention:
- A guest token (random, HttpOnly cookie) allows a few submissions per day.
- A hashed client address allows a larger number per day, so clearing cookies does not reset
  the per-browser quota on its own.
- Submitted text is deleted after GUEST_ANALYSIS_LIMITS["retention_hours"] by
  `purge_expired_data --execute`.

FR-702: a limited first score is produced at submission by the deterministic scoring engine. It
shows an overall estimate, the issue count, and the two most important issue messages. Evidence,
rewrites and history stay behind sign-up. The stored result never contains the submitted text.
The quota check runs in a transaction and is best-effort under heavy concurrency; the per-address
and per-browser throttle scopes also apply.
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import Throttled

from apps.analysis.models import GuestAnalysis, ResumeAnalysis
from apps.analysis.scoring.config import ScoringConfig
from apps.analysis.scoring.document import build_document
from apps.analysis.scoring.engine import score_document

GUEST_RESULT_VERSION = "1.0.0"
TOP_ISSUE_LIMIT = 2
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
LOCKED_FEATURES = [
    "Full list of issues with the lines they refer to",
    "Rewrite suggestions",
    "Saved versions, history and export",
]
GUEST_DISCLAIMER = (
    "This is a first estimate from fixed checks on the text you pasted. It is not an ATS system's "
    "result and not a hiring prediction."
)


def guest_result(text: str) -> dict[str, object]:
    """The limited result a guest sees. Contains no submitted text."""
    report = score_document(build_document(text), config=ScoringConfig.from_settings())
    issues = sorted(report.issues, key=lambda f: SEVERITY_RANK.get(f.severity, 9))
    return {
        "version": GUEST_RESULT_VERSION,
        "overall": report.overall,
        "confidence": report.confidence,
        "issue_count": len(issues),
        "top_issues": [
            {"category": f.category, "severity": f.severity, "message": f.message}
            for f in issues[:TOP_ISSUE_LIMIT]
        ],
        "locked": LOCKED_FEATURES,
        "disclaimer": GUEST_DISCLAIMER,
    }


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

    analysis = GuestAnalysis.objects.create(
        token_hash=token_hash,
        ip_hash=ip_hash,
        resume_text=resume_text,
        expires_at=current + retention_delta(),
    )
    try:
        analysis.result = guest_result(resume_text)
        analysis.status = ResumeAnalysis.Status.COMPLETED
    except Exception as exc:
        analysis.status = ResumeAnalysis.Status.FAILED
        analysis.result = {"error": type(exc).__name__}
    analysis.save(update_fields=["status", "result", "updated_at"])
    return analysis
