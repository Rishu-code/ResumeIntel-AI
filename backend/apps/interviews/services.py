"""Interview session workflows."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.interviews.models import (
    InterviewAnswer,
    InterviewFeedback,
    InterviewQuestion,
    InterviewSession,
)
from apps.interviews.questions import DEFAULT_COUNT, build_plan
from apps.interviews.rubric import DISCLAIMER, MESSAGES, RUBRIC_VERSION, score_answer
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
    result = score_answer(question.text, text)
    InterviewFeedback.objects.create(
        owner=owner,
        answer=answer,
        score=result.score,
        strengths="\n".join(result.strengths),
        improvements="\n".join(result.improvements),
        breakdown=result.breakdown,
        rubric_version=RUBRIC_VERSION,
    )
    record("interview.answer_submitted", actor=owner, obj=answer)
    return answer


@transaction.atomic
def generate_questions(
    session: InterviewSession,
    *,
    actor: Any,
    count: int = DEFAULT_COUNT,
    resume_version: Any | None = None,
) -> list[InterviewQuestion]:
    """Creates the question plan once per session. Built from the job, the resume and fixed
    behavioural questions only."""
    locked = InterviewSession.objects.select_for_update().get(pk=session.pk)
    if locked.status == InterviewSession.Status.COMPLETED:
        raise ValidationError({"status": ["This interview session is already completed."]})
    if locked.questions.exists():
        raise ValidationError({"questions": ["This session already has questions."]})
    job = locked.job
    plan = build_plan(
        role_title=locked.role_title,
        job_title=job.title if job else None,
        job_raw_text=job.raw_text if job else None,
        resume_text=resume_version.content_text if resume_version else None,
        count=count,
    )
    questions = [
        InterviewQuestion.objects.create(session=locked, position=i, category=category, text=text)
        for i, (category, text) in enumerate(plan, start=1)
    ]
    record(
        "interview.questions_generated", actor=actor, obj=locked, metadata={"count": len(questions)}
    )
    return questions


DIMENSIONS = ("structure", "relevance", "specifics", "length")


def session_summary(session: InterviewSession) -> dict[str, Any]:
    questions = list(session.questions.order_by("position"))
    items: list[dict[str, Any]] = []
    scored: list[InterviewFeedback] = []
    for question in questions:
        feedback = None
        try:
            feedback = question.answer.feedback
        except (InterviewAnswer.DoesNotExist, InterviewFeedback.DoesNotExist):
            feedback = None
        if feedback is not None:
            scored.append(feedback)
        items.append(
            {
                "position": question.position,
                "category": question.category,
                "question": question.text,
                "answered": feedback is not None,
                "score": None if feedback is None else feedback.score,
            }
        )
    dimensions: dict[str, float | None] = {}
    for name in DIMENSIONS:
        values = [f.breakdown.get("dimensions", {}).get(name) for f in scored]
        values = [v for v in values if v is not None]
        dimensions[name] = round(sum(values) / len(values), 2) if values else None
    known = {k: v for k, v in dimensions.items() if v is not None}
    weakest = min(known, key=lambda k: known[k]) if known else None
    return {
        "session_id": str(session.pk),
        "status": session.status,
        "questions_total": len(questions),
        "answered": len(scored),
        "unanswered": len(questions) - len(scored),
        "average_score": (round(sum(f.score for f in scored) / len(scored), 1) if scored else None),
        "dimensions": dimensions,
        "weakest_dimension": weakest,
        "next_step": MESSAGES[weakest][1] if weakest else None,
        "items": items,
        "rubric_version": RUBRIC_VERSION,
        "disclaimer": DISCLAIMER,
    }
