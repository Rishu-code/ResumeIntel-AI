"""Analysis workflow.

`queue_analysis` records a queued analysis and nothing else. The scoring engine is not built
yet, so no score, issue or recommendation is written here: the API must not invent results.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.analysis.models import ResumeAnalysis
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record


@transaction.atomic
def queue_analysis(*, owner: Any, resume_version: Any, target_job: Any | None) -> ResumeAnalysis:
    analysis = ResumeAnalysis.objects.create(
        owner=owner,
        resume_version=resume_version,
        target_job=target_job,
    )
    record_usage(owner, UsageRecord.Feature.RESUME_ANALYSIS)
    record("analysis.queued", actor=owner, obj=analysis)
    return analysis
