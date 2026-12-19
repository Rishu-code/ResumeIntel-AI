"""Resume upload and parse workflows.

Upload = validate, store privately, create the resume and a queued parse job. Parsing itself runs in
a Celery task after the transaction commits, so a failed database write never leaves a job behind.
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import PurePosixPath
from typing import Any

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from apps.resumes.api_errors import ResumeApiError
from apps.resumes.models import Resume, ResumeFile, ResumeParseJob
from apps.resumes.parsing.errors import ERROR_MESSAGES, ResumeParseError
from apps.resumes.parsing.upload_checks import check_upload, sanitize_display_name
from core.audit import record

logger = logging.getLogger(__name__)
HEAD_BYTES = 8192
MAX_TITLE_CHARS = 200
# Allow a little multipart overhead on top of the file size when checking Content-Length.
MULTIPART_OVERHEAD = 64 * 1024


def _unique_title(owner: Any, base: str) -> str:
    base = base.strip()[:MAX_TITLE_CHARS] or "Resume"
    candidate, number = base, 2
    while Resume.objects.filter(owner=owner, title=candidate).exists():
        suffix = f" ({number})"
        candidate = f"{base[: MAX_TITLE_CHARS - len(suffix)]}{suffix}"
        number += 1
    return candidate


def check_content_length(content_length: str | None) -> None:
    """Reject oversized bodies before Django writes them to disk."""
    try:
        length = int(content_length or 0)
    except ValueError:
        return
    if length > settings.RESUME_MAX_UPLOAD_BYTES + MULTIPART_OVERHEAD:
        raise ResumeApiError("file_too_large")


def accept_upload(*, owner: Any, uploaded: Any, title: str | None) -> tuple[Resume, ResumeParseJob]:
    limit = settings.RESUME_MAX_UPLOAD_BYTES
    try:
        data: bytes = uploaded.read(limit + 1)
        fmt = check_upload(
            name=uploaded.name or "",
            declared_content_type=getattr(uploaded, "content_type", "") or "",
            size=len(data),
            head=data[:HEAD_BYTES],
        )
    except ResumeParseError as exc:
        raise ResumeApiError(exc.code, exc.message) from exc

    display_name = sanitize_display_name(uploaded.name or "")
    base_title = title or PurePosixPath(display_name).stem
    stored: ResumeFile | None = None
    try:
        with transaction.atomic():
            resume = Resume.objects.create(
                owner=owner,
                title=_unique_title(owner, base_title),
                language="en",
            )
            stored = ResumeFile(
                resume=resume,
                owner=owner,
                original_name=display_name,
                extension=fmt,
                declared_content_type=(getattr(uploaded, "content_type", "") or "")[:100],
                size_bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
            )
            stored.file.save(f"{fmt}", ContentFile(data), save=False)
            stored.save()
            job = ResumeParseJob.objects.create(owner=owner, resume=resume, source_file=stored)
            record(
                "resume.uploaded",
                actor=owner,
                obj=resume,
                metadata={"format": fmt, "size_bytes": len(data), "job_id": str(job.pk)},
            )
            transaction.on_commit(lambda: enqueue_parse(job.pk))
    except Exception:
        if stored is not None and stored.file:
            stored.file.delete(save=False)
        raise
    return resume, job


def request_parse(*, resume: Resume, actor: Any) -> ResumeParseJob:
    """Queue a fresh parse of the stored original file (for example after a parser upgrade)."""
    source = ResumeFile.objects.filter(resume=resume, deleted_at__isnull=True).first()
    if source is None or not source.file:
        raise ResumeApiError("file_missing")
    active = ResumeParseJob.objects.filter(
        resume=resume, status__in=[ResumeParseJob.Status.QUEUED, ResumeParseJob.Status.RUNNING]
    ).exists()
    if active:
        raise ResumeApiError("parse_in_progress")
    job = ResumeParseJob.objects.create(owner=actor, resume=resume, source_file=source)
    record("resume.parse_requested", actor=actor, obj=resume, metadata={"job_id": str(job.pk)})
    transaction.on_commit(lambda: enqueue_parse(job.pk))
    return job


def enqueue_parse(job_id: Any) -> None:
    """Hand the job to Celery. If the broker is down, the job fails visibly, not silently."""
    from apps.resumes.tasks import parse_resume_job

    try:
        result = parse_resume_job.delay(str(job_id))
    except Exception:
        logger.exception("Could not queue resume parse job %s", job_id)
        mark_failed(job_id, "queue_unavailable")
        return
    ResumeParseJob.objects.filter(pk=job_id).update(task_id=result.id or "")


def mark_failed(job_id: Any, code: str, message: str | None = None) -> None:
    """Record a failure with a known code and a safe message. Never stores raw exception text."""
    ResumeParseJob.objects.filter(pk=job_id).update(
        status=ResumeParseJob.Status.FAILED,
        error_code=code,
        error_message=(message or ERROR_MESSAGES.get(code, ERROR_MESSAGES["parse_failed"]))[:300],
        finished_at=timezone.now(),
    )


def delete_source_file(resume: Resume) -> None:
    """Remove the stored original. The parsed text versions are kept until retention purges them."""
    source = ResumeFile.objects.filter(resume=resume).first()
    if source is None or source.deleted_at is not None:
        return
    if source.file:
        source.file.delete(save=False)
    source.file = None
    source.deleted_at = timezone.now()
    source.save(update_fields=["file", "deleted_at", "updated_at"])
