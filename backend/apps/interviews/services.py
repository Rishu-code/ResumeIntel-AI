"""Interview session workflows."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.interviews.models import InterviewAnswer, InterviewQuestion, InterviewSession
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record


@transaction.atomic
def start_session(session: InterviewSession, *, actor: Any) -> InterviewSession:
    locked = InterviewSession.objects.select_for_update().get(pk=session.pk)
    if locked.status != InterviewSession.Status.PLANNED:
        raise ValidationError({"status": ["Only a planned session can be started."]})
    locked.status = InterviewSession.Status.IN_PROGRESS
    locked.started_at = timezone.now()
    locked.save(update_fields=["status", "started_at", "updated_at"])
    record_usage(actor, UsageRecord.Feature.INTERVIEW_SESSION)
    record("interview.started", actor=actor, obj=locked)
    return locked


@transaction.atomic
def complete_session(session: InterviewSession, *, actor: Any) -> InterviewSession:
    locked = InterviewSession.objects.select_for_update().get(pk=session.pk)
    if locked.status != InterviewSession.Status.IN_PROGRESS:
        raise ValidationError({"status": ["Only a session in progress can be completed."]})
    locked.status = InterviewSession.Status.COMPLETED
    locked.completed_at = timezone.now()
    locked.save(update_fields=["status", "completed_at", "updated_at"])
    record("interview.completed", actor=actor, obj=locked)
    return locked


@transaction.atomic
def submit_answer(*, owner: Any, question: InterviewQuestion, text: str) -> InterviewAnswer:
    session = InterviewSession.objects.select_for_update().get(pk=question.session_id)
    if session.status == InterviewSession.Status.COMPLETED:
        raise ValidationError({"question": ["This interview session is already completed."]})
    try:
        answer = InterviewAnswer.objects.create(
            owner=owner,
            question=question,
            text=text,
            word_count=len(text.split()),
        )
    except IntegrityError as exc:
        raise ValidationError({"question": ["This question already has an answer."]}) from exc
    record("interview.answer_submitted", actor=owner, obj=answer)
    return answer
