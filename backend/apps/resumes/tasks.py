"""Celery task that parses one uploaded resume.

Delivery can be repeated (acks are late), so the job is claimed with a conditional update. A second
delivery finds the job no longer queued and does nothing.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Any

from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.resumes.models import ResumeParseJob, ResumeParseResult, ResumeVersion
from apps.resumes.parsing.errors import ResumeParseError
from apps.resumes.parsing.pipeline import ParseOutcome, parse_document
from apps.resumes.services import create_resume_version
from apps.resumes.uploads import mark_failed
from core.audit import record

logger = logging.getLogger(__name__)
MAX_SECTION_BODY = 20_000


@shared_task(name="resumes.parse_resume_job")
def parse_resume_job(job_id: str) -> str:
    claimed = ResumeParseJob.objects.filter(pk=job_id, status=ResumeParseJob.Status.QUEUED).update(
        status=ResumeParseJob.Status.RUNNING,
        progress=10,
        started_at=timezone.now(),
    )
    if not claimed:
        return "skipped"
    try:
        _run(job_id)
    except SoftTimeLimitExceeded:
        mark_failed(job_id, "parse_timeout")
    except Exception:
        logger.exception("Resume parse job %s failed", job_id)
        mark_failed(job_id, "parse_failed")
    return ResumeParseJob.objects.values_list("status", flat=True).get(pk=job_id)


def _run(job_id: str) -> None:
    job = ResumeParseJob.objects.select_related("resume", "source_file", "owner").get(pk=job_id)
    source = job.source_file
    if source is None or source.deleted_at is not None or not source.file:
        mark_failed(job_id, "file_missing")
        return
    if job.resume.deleted_at is not None:
        mark_failed(job_id, "resume_deleted")
        return

    try:
        with source.file.open("rb") as handle:
            data: bytes = handle.read(settings.RESUME_MAX_UPLOAD_BYTES + 1)
        if len(data) > settings.RESUME_MAX_UPLOAD_BYTES:
            raise ResumeParseError("file_too_large")
        if hashlib.sha256(data).hexdigest() != source.sha256:
            # The stored bytes no longer match what was uploaded. Do not parse them.
            raise ResumeParseError("parse_failed", "The stored file failed its integrity check.")
        ResumeParseJob.objects.filter(pk=job_id).update(progress=40)
        outcome = parse_document(data, source.extension)
    except ResumeParseError as exc:
        mark_failed(job_id, exc.code, exc.message)
        return

    ResumeParseJob.objects.filter(pk=job_id).update(progress=80)
    with transaction.atomic():
        version = create_resume_version(
            resume=job.resume,
            actor=job.owner,
            source=ResumeVersion.Source.UPLOAD_PARSED,
            content_text=outcome.text,
            sections=_section_rows(outcome),
        )
        ResumeParseResult.objects.create(
            version=version,
            data=outcome.parsed.model_dump(mode="json"),
            pages=outcome.pages,
            overall_confidence=outcome.parsed.overall_confidence,
        )
        ResumeParseJob.objects.filter(pk=job_id).update(
            status=ResumeParseJob.Status.SUCCEEDED,
            progress=100,
            version=version,
            finished_at=timezone.now(),
        )
        record(
            "resume.parsed",
            actor=job.owner,
            obj=version,
            metadata={
                "job_id": str(job.pk),
                "format": source.extension,
                "warning_count": len(outcome.parsed.warnings),
                "overall_confidence": outcome.parsed.overall_confidence,
            },
        )


_KIND_MAP = {
    "summary": "summary",
    "objective": "objective",
    "experience": "experience",
    "education": "education",
    "skills": "skills",
    "soft_skills": "soft_skills",
    "projects": "projects",
    "certifications": "certifications",
    "achievements": "achievements",
    "languages": "languages",
}


def _section_rows(outcome: ParseOutcome) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for section in outcome.sections:
        body = section.body[:MAX_SECTION_BODY]
        if not body:
            continue
        rows.append(
            {
                "kind": _KIND_MAP.get(section.kind, "other"),
                "heading": (section.heading or ("Header" if section.kind == "header" else ""))[
                    :120
                ],
                "body": body,
            }
        )
    return rows
