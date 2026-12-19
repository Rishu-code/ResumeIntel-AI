"""Resume workflows. Versions are created under a row lock so version numbers stay sequential."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from django.db.models import Max
from rest_framework.exceptions import ValidationError

from apps.resumes.models import Resume, ResumeSection, ResumeVersion
from core.audit import record


@transaction.atomic
def create_resume(*, owner: Any, title: str, language: str = "en") -> Resume:
    if Resume.objects.filter(owner=owner, title=title).exists():
        raise ValidationError({"title": ["You already have a resume with this title."]})
    try:
        resume = Resume.objects.create(owner=owner, title=title, language=language)
    except IntegrityError as exc:
        raise ValidationError({"title": ["You already have a resume with this title."]}) from exc
    record("resume.created", actor=owner, obj=resume)
    return resume


@transaction.atomic
def soft_delete_resume(resume: Resume, *, actor: Any) -> None:
    # The original upload is removed at once. Parsed versions stay until retention purges them.
    from apps.resumes.uploads import delete_source_file

    delete_source_file(resume)
    resume.soft_delete()
    record("resume.deleted", actor=actor, obj=resume)


@transaction.atomic
def create_resume_version(
    *,
    resume: Resume,
    actor: Any,
    source: str,
    content_text: str,
    sections: list[dict[str, Any]] | None = None,
) -> ResumeVersion:
    # Lock the parent so two saves cannot compute the same next version number.
    locked = Resume.all_objects.select_for_update().get(pk=resume.pk)
    if locked.deleted_at is not None:
        raise ValidationError({"resume": ["This resume has been deleted."]})

    last = ResumeVersion.objects.filter(resume=locked).aggregate(last=Max("version_number"))["last"]
    version = ResumeVersion.objects.create(
        resume=locked,
        version_number=(last or 0) + 1,
        source=source,
        content_text=content_text,
        created_by=actor,
    )
    for position, section in enumerate(sections or [], start=1):
        ResumeSection.objects.create(version=version, position=position, **section)
    record(
        "resume.version_created",
        actor=actor,
        obj=version,
        metadata={"resume_id": str(locked.pk), "version_number": version.version_number},
    )
    return version
