"""Job description and match workflows."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from apps.jobs.models import JobDescription, JobMatch, JobRequirement
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record


@transaction.atomic
def create_job_description(
    *,
    owner: Any,
    data: dict[str, Any],
    requirements: list[dict[str, Any]] | None = None,
) -> JobDescription:
    job = JobDescription.objects.create(owner=owner, **data)
    for position, requirement in enumerate(requirements or [], start=1):
        JobRequirement.objects.create(job=job, position=position, **requirement)
    record("job.created", actor=owner, obj=job, metadata={"requirements": len(requirements or [])})
    return job


@transaction.atomic
def queue_job_match(*, owner: Any, job: JobDescription, resume_version: Any) -> JobMatch:
    """Creates a queued match. Scoring is performed by the analysis pipeline, not here."""
    try:
        match = JobMatch.objects.create(owner=owner, job=job, resume_version=resume_version)
    except IntegrityError as exc:
        raise ValidationError(
            {"resume_version": ["This resume version is already matched to this job."]}
        ) from exc
    record_usage(owner, UsageRecord.Feature.JOB_MATCH)
    record("job_match.queued", actor=owner, obj=match)
    return match
