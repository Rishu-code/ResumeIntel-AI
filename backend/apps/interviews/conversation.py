"""Practice interview workflow: start, answer, adaptive follow-ups, complete, feedback, history.

State rules (these make recovery after a reload safe):
- Questions are answered in order. The current question is the first one without an answer.
- Answering a question twice returns a conflict and does not create a second answer.
- Answering after completion, or answering a question that is not current, returns a conflict.
- The full state can be read at any time, so a page can resume from the server.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.interviews.evaluation import (
    DIMENSIONS,
    DISCLAIMER,
    EVALUATION_VERSION,
    FOLLOW_UP_BELOW,
    PROFILE_FOR_TYPE,
    evaluate_answer,
    follow_up_text,
    improved_outline,
    weakest_dimension,
)
from apps.interviews.models import (
    InterviewAnswer,
    InterviewFeedback,
    InterviewQuestion,
    InterviewSession,
)
from apps.interviews.plans import (
    FOLLOW_UPS_ALLOWED,
    MAX_QUESTIONS,
    TIME_LIMIT_SECONDS,
    build_conversation_plan,
)
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record

MAX_ELAPSED_SECONDS = 3600
ADVICE: dict[str, str] = {
    "relevance": "Answer the question directly, using its key terms, before adding detail.",
    "technical_coverage": "Name the concepts behind your work and say how you used them.",
    "completeness": (
        "Cover the situation, your action and the result, with a number if you have one."
    ),
    "clarity": "Lead with a clear sentence, then keep sentences short.",
}


class StateConflict(APIException):
    """A valid request that the interview's current state does not allow. `error_code` names
    the reason, so the page can recover (for example, reload the state after `already_answered`)."""

    status_code = 409
    default_detail = "This interview cannot take that action right now."
    default_code = "conflict"

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail=detail, code=code)
        self.error_code = code


def _limit(session: InterviewSession) -> int:
    return TIME_LIMIT_SECONDS[session.difficulty]


@transaction.atomic
def start_interview(
    *,
    owner: Any,
    role_title: str,
    interview_type: str,
    difficulty: str,
    job: Any | None = None,
    resume_version: Any | None = None,
    voice: bool = False,
    voice_consent: bool = False,
) -> InterviewSession:
    if voice and not voice_consent:
        raise ValidationError(
            {"voice_consent": ["Voice needs your consent. Tick the box to use the microphone."]}
        )
    now = timezone.now()
    session = InterviewSession.objects.create(
        owner=owner,
        job=job,
        resume_version=resume_version,
        role_title=role_title,
        interview_type=interview_type,
        difficulty=difficulty,
        status=InterviewSession.Status.IN_PROGRESS,
        started_at=now,
        voice_enabled=voice,
        voice_consent_at=now if voice else None,
    )
    resume_text = resume_version.content_text if resume_version else None
    plan = build_conversation_plan(
        interview_type=interview_type,
        difficulty=difficulty,
        role_title=role_title,
        job_title=job.title if job else None,
        job_raw_text=job.raw_text if job else None,
        resume_text=resume_text,
    )
    InterviewQuestion.objects.bulk_create(
        InterviewQuestion(
            session=session, position=i, category=item.category, text=item.text, skill=item.skill
        )
        for i, item in enumerate(plan, start=1)
    )
    record_usage(owner, UsageRecord.Feature.INTERVIEW_SESSION)
    record(
        "interview.practice_started",
        actor=owner,
        obj=session,
        metadata={"type": interview_type, "difficulty": difficulty, "voice": voice},
    )
    return session


def current_question(session: InterviewSession) -> InterviewQuestion | None:
    answered = InterviewAnswer.objects.filter(question__session=session).values("question_id")
    return session.questions.exclude(pk__in=answered).order_by("position").first()


def interview_state(session: InterviewSession) -> dict[str, Any]:
    answered_ids = set(
        InterviewAnswer.objects.filter(question__session=session).values_list(
            "question_id", flat=True
        )
    )
    current = current_question(session)
    questions = [
        {
            "id": str(q.pk),
            "position": q.position,
            "category": q.category,
            "text": q.text,
            "skill": q.skill,
            "is_follow_up": q.parent_id is not None,
            "answered": q.pk in answered_ids,
        }
        for q in session.questions.order_by("position")
    ]
    return {
        "id": str(session.pk),
        "role_title": session.role_title,
        "interview_type": session.interview_type,
        "difficulty": session.difficulty,
        "status": session.status,
        "voice_enabled": session.voice_enabled,
        "voice_consent_at": session.voice_consent_at,
        "transcript_deleted": session.transcript_deleted_at is not None,
        "time_limit_seconds": _limit(session),
        "follow_ups_allowed": FOLLOW_UPS_ALLOWED[session.difficulty],
        "questions": questions,
        "answered": len(answered_ids),
        "total": len(questions),
        "current_question_id": str(current.pk) if current else None,
        "started_at": session.started_at,
        "completed_at": session.completed_at,
    }


def _insert_after(
    session: InterviewSession, parent: InterviewQuestion, text: str
) -> InterviewQuestion:
    """Places a follow-up directly after its parent and keeps positions contiguous. The two-step
    shift avoids clashing with the unique (session, position) constraint mid-update."""
    base = parent.position
    session.questions.filter(position__gt=base).update(position=F("position") + 1000)
    session.questions.filter(position__gt=base + 1000).update(position=F("position") - 999)
    return InterviewQuestion.objects.create(
        session=session,
        position=base + 1,
        category="follow_up",
        text=text,
        parent=parent,
        skill=parent.skill,
    )


@transaction.atomic
def answer_question(
    *,
    session_id: Any,
    owner: Any,
    question: InterviewQuestion,
    text: str,
    elapsed_seconds: int | None = None,
    input_mode: str = "text",
) -> dict[str, Any]:
    session = InterviewSession.objects.select_for_update().get(pk=session_id)
    if session.status == InterviewSession.Status.COMPLETED:
        raise StateConflict("interview_completed", "This interview is already completed.")
    if session.status != InterviewSession.Status.IN_PROGRESS:
        raise StateConflict("not_started", "Start the interview before answering.")
    if question.session_id != session.pk:
        raise NotFound("That question is not part of this interview.")
    if InterviewAnswer.objects.filter(question=question).exists():
        raise StateConflict("already_answered", "This question already has an answer.")
    current = current_question(session)
    if current is None or current.pk != question.pk:
        raise StateConflict("not_current_question", "Answer the current question first.")

    elapsed = None
    if elapsed_seconds is not None:
        elapsed = max(0, min(int(elapsed_seconds), MAX_ELAPSED_SECONDS))
    timed_out = elapsed is not None and elapsed >= _limit(session)

    earlier_weak = _earlier_weak_dimensions(session)
    evaluation = evaluate_answer(
        question.text,
        text,
        profile=PROFILE_FOR_TYPE[session.interview_type],
        skill=question.skill or None,
    )
    answer = InterviewAnswer.objects.create(
        owner=owner,
        question=question,
        text=text,
        word_count=len(text.split()),
        input_mode=input_mode,
        elapsed_seconds=elapsed,
        timed_out=timed_out,
    )
    feedback = InterviewFeedback.objects.create(
        owner=owner,
        answer=answer,
        score=evaluation.score,
        strengths="\n".join(evaluation.strengths),
        improvements="\n".join(evaluation.improvements),
        breakdown={
            **evaluation.breakdown(),
            "outline": improved_outline(question.text, text, evaluation.dimensions),
            "timed_out": timed_out,
        },
        rubric_version=EVALUATION_VERSION,
    )

    follow_up_added = False
    total = session.questions.count()
    if (
        question.parent_id is None
        and FOLLOW_UPS_ALLOWED[session.difficulty]
        and not question.follow_ups.exists()
        and total < MAX_QUESTIONS
    ):
        follow_up = follow_up_text(
            question=question.text,
            dimensions=evaluation.dimensions,
            concept_check=evaluation.concept_check,
            answer_text=text,
            earlier_weak=earlier_weak,
        )
        if follow_up:
            _insert_after(session, question, follow_up)
            follow_up_added = True

    record(
        "interview.practice_answered",
        actor=owner,
        obj=answer,
        metadata={"score": feedback.score, "follow_up_added": follow_up_added},
    )
    upcoming = current_question(session)
    return {
        "answer_id": str(answer.pk),
        "feedback": feedback,
        "follow_up_added": follow_up_added,
        "current_question_id": str(upcoming.pk) if upcoming else None,
        "all_answered": upcoming is None,
    }


def _earlier_weak_dimensions(session: InterviewSession) -> list[str]:
    weak: Counter[str] = Counter()
    for feedback in InterviewFeedback.objects.filter(answer__question__session=session):
        dims = feedback.breakdown.get("dimensions", {})
        for name, value in dims.items():
            if value is not None and value < FOLLOW_UP_BELOW:
                weak[name] += 1
    return [name for name, _count in weak.most_common()]


@transaction.atomic
def complete_interview(session: InterviewSession, *, actor: Any) -> InterviewSession:
    locked = InterviewSession.objects.select_for_update().get(pk=session.pk)
    if locked.status == InterviewSession.Status.COMPLETED:
        raise StateConflict("already_completed", "This interview is already completed.")
    if locked.status != InterviewSession.Status.IN_PROGRESS:
        raise StateConflict("not_started", "Start the interview before completing it.")
    locked.status = InterviewSession.Status.COMPLETED
    locked.completed_at = timezone.now()
    locked.save(update_fields=["status", "completed_at", "updated_at"])
    record("interview.practice_completed", actor=actor, obj=locked)
    return locked


def feedback_report(session: InterviewSession) -> dict[str, Any]:
    questions = list(session.questions.select_related("answer__feedback").order_by("position"))
    items: list[dict[str, Any]] = []
    scored: list[InterviewFeedback] = []
    for question in questions:
        answer = getattr(question, "answer", None)
        feedback = getattr(answer, "feedback", None) if answer else None
        if feedback is not None:
            scored.append(feedback)
        dims = feedback.breakdown.get("dimensions", {}) if feedback else {}
        items.append(
            {
                "position": question.position,
                "category": question.category,
                "question": question.text,
                "skill": question.skill,
                "is_follow_up": question.parent_id is not None,
                "answered": feedback is not None,
                "transcript": answer.text if answer else None,
                "score": feedback.score if feedback else None,
                "dimensions": dims or None,
                "strengths": _lines(feedback.strengths) if feedback else [],
                "improvements": _lines(feedback.improvements) if feedback else [],
                "concept_check": feedback.breakdown.get("concept_check") if feedback else None,
                "outline": feedback.breakdown.get("outline") if feedback else None,
                "timed_out": feedback.breakdown.get("timed_out") if feedback else None,
            }
        )
    averages = _dimension_averages(scored)
    weakest = weakest_dimension(averages)
    return {
        "session_id": str(session.pk),
        "status": session.status,
        "interview_type": session.interview_type,
        "difficulty": session.difficulty,
        "transcript_deleted": session.transcript_deleted_at is not None,
        "questions_total": len(questions),
        "answered": len(scored),
        "average_score": (round(sum(f.score for f in scored) / len(scored), 1) if scored else None),
        "dimensions": averages,
        "weakest_dimension": weakest,
        "next_step": ADVICE[weakest] if weakest else None,
        "items": items,
        "evaluation_version": EVALUATION_VERSION,
        "disclaimer": DISCLAIMER,
    }


def _lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip()]


def _dimension_averages(feedbacks: list[InterviewFeedback]) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for name in DIMENSIONS:
        values = [
            f.breakdown.get("dimensions", {}).get(name)
            for f in feedbacks
            if f.breakdown.get("dimensions", {}).get(name) is not None
        ]
        out[name] = round(sum(values) / len(values), 2) if values else None
    return out


@transaction.atomic
def delete_transcript(session: InterviewSession, *, actor: Any) -> InterviewSession:
    """Deletes the answers, their feedback and the generated questions (they quote the resume and
    the job). Keeps the session row with its type, difficulty and dates, so history still shows
    that a practice happened, without any text or scores."""
    locked = InterviewSession.objects.select_for_update().get(pk=session.pk)
    InterviewAnswer.objects.filter(question__session=locked).delete()
    locked.questions.all().delete()
    locked.status = InterviewSession.Status.COMPLETED
    locked.completed_at = locked.completed_at or timezone.now()
    locked.transcript_deleted_at = timezone.now()
    locked.voice_enabled = False
    locked.save(
        update_fields=[
            "status",
            "completed_at",
            "transcript_deleted_at",
            "voice_enabled",
            "updated_at",
        ]
    )
    record("interview.transcript_deleted", actor=actor, obj=locked)
    return locked


def history(owner: Any) -> dict[str, Any]:
    sessions = list(
        InterviewSession.objects.filter(owner=owner)
        .prefetch_related("questions__answer__feedback")
        .order_by("-created_at")
    )
    rows: list[dict[str, Any]] = []
    completed_scores: list[tuple[InterviewSession, list[InterviewFeedback]]] = []
    for session in sessions:
        feedbacks = [
            q.answer.feedback
            for q in session.questions.all()
            if getattr(getattr(q, "answer", None), "feedback", None) is not None
        ]
        average = round(sum(f.score for f in feedbacks) / len(feedbacks), 1) if feedbacks else None
        rows.append(
            {
                "id": str(session.pk),
                "role_title": session.role_title,
                "interview_type": session.interview_type,
                "difficulty": session.difficulty,
                "status": session.status,
                "answered": len(feedbacks),
                "average_score": average,
                "transcript_deleted": session.transcript_deleted_at is not None,
                "created_at": session.created_at,
                "completed_at": session.completed_at,
            }
        )
        if session.status == InterviewSession.Status.COMPLETED and feedbacks:
            completed_scores.append((session, feedbacks))

    scored = [row for row in rows if row["average_score"] is not None]
    all_feedback = [f for _s, fs in completed_scores for f in fs]
    trend = [
        round(sum(f.score for f in fs) / len(fs), 1)
        for _s, fs in reversed(completed_scores)  # oldest first
    ][-10:]
    best = max(scored, key=lambda r: r["average_score"]) if scored else None
    worst = min(scored, key=lambda r: r["average_score"]) if scored else None
    return {
        "sessions": rows,
        "analytics": {
            "completed_count": len(completed_scores),
            "average_score": (
                round(sum(f.score for f in all_feedback) / len(all_feedback), 1)
                if all_feedback
                else None
            ),
            "dimensions": _dimension_averages(all_feedback),
            "trend": trend,
            "best_session_id": best["id"] if best else None,
            "weakest_session_id": worst["id"] if worst else None,
        },
        "evaluation_version": EVALUATION_VERSION,
        "disclaimer": DISCLAIMER,
    }
