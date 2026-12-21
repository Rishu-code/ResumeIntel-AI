"""Mock interviews (Phase 14): question plans, the answer rubric, feedback and the summary."""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.interviews.models import InterviewFeedback, InterviewQuestion, InterviewSession
from apps.interviews.questions import BEHAVIOURAL, build_plan
from apps.interviews.rubric import RUBRIC_VERSION, score_answer
from apps.interviews.services import generate_questions, session_summary, submit_answer
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion

pytestmark = pytest.mark.django_db
API = "/api/v1"

JOB_TEXT = """About the role
We are hiring a backend engineer.

Requirements
- 3+ years of experience with Python and Django
- Strong PostgreSQL and Docker skills

Preferred
- Kubernetes or Celery experience

Responsibilities
- Build and maintain REST APIs
"""

QUESTION = "Tell me about a time you improved a slow service."
STRONG = (
    "When our billing service was slow, I was responsible for finding the cause. "
    "I profiled the queries, added an index and rewrote the N+1 loop. As a result, p95 latency "
    "dropped by 40 percent and the team stopped getting paged for timeouts. We also added a "
    "regression test so the slowdown would be caught before release next time, which saved "
    "about two hours of on-call work each week for the whole group."
)
WEAK = "I fixed it."


# ---------- rubric ----------


def test_a_structured_answer_with_numbers_scores_high() -> None:
    result = score_answer(QUESTION, STRONG)
    assert result.score >= 8
    assert result.breakdown["dimensions"]["structure"] == 1.0
    assert result.breakdown["dimensions"]["specifics"] == 1.0
    assert result.strengths and not any("length" in m for m in result.improvements)


def test_a_one_line_answer_scores_low_and_says_what_to_change() -> None:
    result = score_answer(QUESTION, WEAK)
    assert result.score <= 3
    assert result.breakdown["dimensions"]["length"] == 0.2
    assert any("Aim for roughly 60 to 220 words" in m for m in result.improvements)


def test_scoring_is_deterministic_and_dimensions_are_bounded() -> None:
    first = score_answer(QUESTION, STRONG)
    second = score_answer(QUESTION, STRONG)
    assert first == second
    assert all(0 <= v <= 1 for v in first.breakdown["dimensions"].values())
    assert 0 <= first.score <= 10


# ---------- question plans ----------


def test_questions_come_from_the_job_and_the_resume_only() -> None:
    plan = build_plan(
        role_title="Backend engineer",
        job_title="Backend engineer",
        job_raw_text=JOB_TEXT,
        resume_text="Jane\n- Built the billing API used by 40 teams\n",
        count=12,
    )
    texts = [text for _, text in plan]
    assert any("How have you used Python" in t for t in texts)
    assert any("3+ years of experience" in t for t in texts)
    assert any("Built the billing API used by 40 teams" in t for t in texts)
    assert any("How would you approach learning Celery" in t for t in texts)
    # Behavioural questions are always the fixed bank.
    assert all(q in texts for q in BEHAVIOURAL)


def test_without_a_job_the_plan_uses_only_motivation_resume_and_behavioural() -> None:
    plan = build_plan(role_title="Data analyst", count=12)
    categories = {c for c, _ in plan}
    assert categories == {"motivation", "behavioural"}
    assert plan[0][1] == "Why are you interested in the Data analyst role?"


def test_the_plan_respects_its_count() -> None:
    assert len(build_plan(role_title="Engineer", count=3)) == 3
    with pytest.raises(ValueError):
        build_plan(role_title="Engineer", count=0)


# ---------- service and API ----------


@pytest.fixture
def job(user_a: Any) -> JobDescription:
    return JobDescription.objects.create(owner=user_a, title="Backend engineer", raw_text=JOB_TEXT)


@pytest.fixture
def session(user_a: Any, job: JobDescription) -> InterviewSession:
    return InterviewSession.objects.create(owner=user_a, job=job, role_title="Backend engineer")


def test_generate_questions_once_then_refuse(session: InterviewSession, user_a: Any) -> None:
    questions = generate_questions(session, actor=user_a, count=5)
    assert [q.position for q in questions] == [1, 2, 3, 4, 5]
    from rest_framework.exceptions import ValidationError

    with pytest.raises(ValidationError):
        generate_questions(session, actor=user_a, count=5)


def test_submitting_an_answer_creates_feedback_with_its_breakdown(
    session: InterviewSession, user_a: Any
) -> None:
    question = InterviewQuestion.objects.create(
        session=session, position=1, category="behavioural", text=QUESTION
    )
    submit_answer(owner=user_a, question=question, text=STRONG)
    feedback = InterviewFeedback.objects.get(answer__question=question)
    assert feedback.rubric_version == RUBRIC_VERSION
    assert feedback.score >= 8
    assert set(feedback.breakdown["dimensions"]) == {
        "structure",
        "relevance",
        "specifics",
        "length",
    }


def test_summary_counts_answers_and_names_the_weakest_dimension(
    session: InterviewSession, user_a: Any
) -> None:
    generate_questions(session, actor=user_a, count=3)
    first = session.questions.get(position=1)
    submit_answer(owner=user_a, question=first, text=STRONG)
    summary = session_summary(session)
    assert summary["questions_total"] == 3
    assert summary["answered"] == 1
    assert summary["unanswered"] == 2
    assert summary["average_score"] >= 8
    assert summary["weakest_dimension"] is not None
    assert summary["next_step"]
    assert summary["items"][0]["answered"] is True
    assert summary["items"][1]["answered"] is False


def test_api_generates_questions_and_returns_summary(
    client_a: APIClient, session: InterviewSession, resume_a: Resume, user_a: Any
) -> None:
    version = ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text="Jane\n- Cut build time by 50% in 2024\n",
        created_by=user_a,
    )
    response = client_a.post(
        f"{API}/interview-sessions/{session.pk}/generate-questions/",
        {"count": 6, "resume_version": str(version.pk)},
        format="json",
    )
    assert response.status_code == 201
    body = response.json()["data"]
    assert len(body) == 6
    assert any(item["category"] == "resume" for item in body)

    summary = client_a.get(f"{API}/interview-sessions/{session.pk}/summary/").json()["data"]
    assert summary["questions_total"] == 6
    assert summary["answered"] == 0
    assert summary["average_score"] is None


def test_api_refuses_count_out_of_range_and_other_users(
    client_a: APIClient, client_b: APIClient, session: InterviewSession
) -> None:
    bad = client_a.post(
        f"{API}/interview-sessions/{session.pk}/generate-questions/", {"count": 99}, format="json"
    )
    assert bad.status_code == 400
    other = client_b.post(
        f"{API}/interview-sessions/{session.pk}/generate-questions/", {}, format="json"
    )
    assert other.status_code == 404
    assert client_b.get(f"{API}/interview-sessions/{session.pk}/summary/").status_code == 404


def test_feedback_is_read_only_through_the_api(
    client_a: APIClient, session: InterviewSession, user_a: Any
) -> None:
    question = InterviewQuestion.objects.create(
        session=session, position=1, category="behavioural", text=QUESTION
    )
    submit_answer(owner=user_a, question=question, text=STRONG)
    response = client_a.get(f"{API}/interview-feedback/")
    assert response.status_code == 200
    item = response.json()["data"][0]
    assert "breakdown" in item and item["rubric_version"] == RUBRIC_VERSION
    assert (
        client_a.post(f"{API}/interview-feedback/", {"score": 10}, format="json").status_code == 405
    )


def test_feedback_api_returns_strengths_and_improvements_as_lists() -> None:
    # Browser check: the API returned plain text and the feedback view crashed on `.map`.
    from apps.interviews.models import InterviewFeedback
    from apps.interviews.serializers import InterviewFeedbackSerializer

    feedback = InterviewFeedback(
        score=6,
        strengths="Clear structure.\nRelevant to the question.",
        improvements="Add a result.",
        breakdown={},
        rubric_version="1.0.0",
    )
    data = InterviewFeedbackSerializer(feedback).data
    assert data["strengths"] == ["Clear structure.", "Relevant to the question."]
    assert data["improvements"] == ["Add a result."]
