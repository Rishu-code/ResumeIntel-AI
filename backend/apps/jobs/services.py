"""Job description and match workflows."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from apps.jobs.matching.matcher import RUBRIC_VERSION, match_text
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
def run_job_match(*, owner: Any, job: JobDescription, resume_version: Any) -> JobMatch:
    """Scores one resume version against one job with the deterministic matcher.

    One match row exists per (job, resume version). Running it again replaces the stored result.
    """
    if job.owner_id != owner.pk or resume_version.resume.owner_id != owner.pk:
        raise ValidationError({"detail": ["Both the job and the resume must belong to you."]})
    result = match_text(job.title, job.raw_text, resume_version.content_text)
    score = result["score"]
    try:
        match, _ = JobMatch.objects.update_or_create(
            job=job,
            resume_version=resume_version,
            defaults={
                "owner": owner,
                "status": JobMatch.Status.COMPLETED,
                "score": None if score is None else round(score),
                "matched_terms": result["matched_terms"],
                "missing_terms": result["missing_terms"],
                "rubric_version": RUBRIC_VERSION,
                "result": result,
            },
        )
    except IntegrityError as exc:  # pragma: no cover - guarded by the unique constraint
        raise ValidationError({"detail": ["The match could not be stored."]}) from exc
    record_usage(owner, UsageRecord.Feature.JOB_MATCH)
    record("job_match.completed", actor=owner, obj=match, metadata={"score": score})
    return match


def compare_jobs(
    *, owner: Any, jobs: list[JobDescription], resume_version: Any
) -> list[dict[str, Any]]:
    """Runs the matcher for each job and returns one comparison row per job, best first."""
    rows: list[dict[str, Any]] = []
    for job in jobs:
        match = run_job_match(owner=owner, job=job, resume_version=resume_version)
        result = match.result
        experience = next((r for r in result["evidence_matrix"] if r["kind"] == "experience"), None)
        rows.append(
            {
                "job_id": str(job.pk),
                "job_title": job.title,
                "company": job.company,
                "match_id": str(match.pk),
                "score": result["score"],
                "required_skill_count": len(result["requirements"]["required_skills"]),
                "matched_required_skills": result["matched_skills"],
                "missing_required_skills": result["missing_required_skills"],
                "missing_preferred_skills": result["missing_preferred_skills"],
                "experience_alignment": experience["status"] if experience else "not_requested",
                "improvement_opportunities": result["improvement_suggestions"][:5],
                "disclaimer": result["disclaimer"],
            }
        )
    rows.sort(key=lambda row: (row["score"] is None, -(row["score"] or 0)))
    return rows
