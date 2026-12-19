from __future__ import annotations

from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.github_analysis.models import GitHubAnalysis
from core.audit import record


@transaction.atomic
def create_github_analysis(*, owner: Any, username: str) -> GitHubAnalysis:
    """Records consent and queues the analysis. Only reachable when the feature flag is on."""
    analysis = GitHubAnalysis.objects.create(
        owner=owner,
        username=username,
        consent_given_at=timezone.now(),
        consent_version=settings.GITHUB_CONSENT_VERSION,
    )
    record("github_analysis.queued", actor=owner, obj=analysis)
    return analysis
