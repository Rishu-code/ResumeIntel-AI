"""Practice interview flow: start, adaptive answers, state recovery, completion, feedback, history,
transcript deletion and ownership (Phase 18)."""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.interviews.models import InterviewAnswer, InterviewQuestion, InterviewSession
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
RESUME = """Jane Example
Experience
Backend Engineer, Acme Ltd
- Built REST APIs in Django and PostgreSQL, cutting p95 latency by 40% in 2024
- Led a migration of billing jobs to Celery workers over six months
Skills
Python, Django, PostgreSQL, Docker
Education
B.Sc. Computer Science
"""
STRONG = (
    "When our team needed to learn Kubernetes quickly, I was responsible for the rollout plan. "
    "I read the docs, built a test cluster and ran two workshops. As a result, we shipped the "
    "migration in six weeks, which reduced incidents by 30 percent and saved about four hours of "
    "manual work each week."
)
WEAK = "I fixed it."


@pytest.fixture
def job(user_a: Any) -> JobDescription:
    return JobDescription.objects.create(owner=user_a, title="Backend engineer", raw_text=JOB_TEXT)


@pytest.fixture
def resume_version(user_a: Any) -> ResumeVersion:
    resume = Resume.objects.create(owner=user_a, title="Jane resume")
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=RESUME,
        created_by=user_a,
    )


def _start(client: APIClient, **body: Any) -> dict[str, Any]:
    payload = {"interview_type": "behavioral", "difficulty": "medium", "role_title": "Analyst"}
    payload.update(body)
    response = client.post(f"{API}/interviews/start/", payload, format="json")
    assert response.status_code == 201, response.content
    return response.json()["data"]


def _answer(client: APIClient, session_id: str, question_id: str, text: str, **extra: Any) -> Any:
    body = {"question": question_id, "text": text, **extra}
    return client.post(f"{API}/interviews/{session_id}/answer/", body, format="json")


def _state(client: APIClient, session_id: str) -> dict[str, Any]:
    response = client.get(f"{API}/interviews/{session_id}/")
    assert response.status_code == 200
    return response.json()["data"]


# ---------- start ----------


def test_start_creates_an_in_progress_session_with_a_plan(
    client_a: APIClient, job: JobDescription, resume_version: ResumeVersion
) -> None:
    data = _start(
        client_a,
        interview_type="technical",
        difficulty="medium",
        job=str(job.pk),
        resume_version=str(resume_version.pk),
        role_title="",
    )
    assert data["status"] == "in_progress"
    assert data["total"] == 7
    assert data["role_title"] == "Backend engineer"
    assert [q["position"] for q in data["questions"]] == list(range(1, 8))
    assert data["current_question_id"] == data["questions"][0]["id"]
    assert any(q["skill"] == "python" for q in data["questions"])
    assert data["time_limit_seconds"] == 120


def test_start_needs_a_role_title_or_a_job(client_a: APIClient) -> None:
    response = client_a.post(f"{API}/interviews/start/", {}, format="json")
    assert response.status_code == 400
    assert "role_title" in str(response.json())


def test_start_refuses_another_users_job_and_resume(
    client_b: APIClient, job: JobDescription, resume_version: ResumeVersion
) -> None:
    response = client_b.post(
        f"{API}/interviews/start/",
        {"role_title": "Analyst", "job": str(job.pk)},
        format="json",
    )
    assert response.status_code == 400
    response = client_b.post(
        f"{API}/interviews/start/",
        {"role_title": "Analyst", "resume_version": str(resume_version.pk)},
        format="json",
    )
    assert response.status_code == 400


def test_voice_needs_consent(client_a: APIClient) -> None:
    response = client_a.post(
        f"{API}/interviews/start/",
        {"role_title": "Analyst", "voice": True, "voice_consent": False},
        format="json",
    )
    assert response.status_code == 400
    assert "voice_consent" in str(response.json())


def test_voice_with_consent_records_when_consent_was_given(client_a: APIClient) -> None:
    data = _start(client_a, voice=True, voice_consent=True)
    assert data["voice_enabled"] is True
    assert data["voice_consent_at"] is not None


def test_anonymous_users_cannot_start(anon_client: APIClient) -> None:
    response = anon_client.post(f"{API}/interviews/start/", {"role_title": "x"}, format="json")
    assert response.status_code in (401, 403)


# ---------- answering and adaptive follow-ups ----------


def test_answering_the_current_question_returns_feedback_and_advances(client_a: APIClient) -> None:
    data = _start(client_a)
    first = data["current_question_id"]
    response = _answer(client_a, data["id"], first, STRONG)
    assert response.status_code == 201
    body = response.json()["data"]
    assert 0 <= body["feedback"]["score"] <= 10
    assert body["feedback"]["rubric_version"] == "2.0.0"
    assert body["feedback"]["breakdown"]["profile"] == "behavioral"
    assert body["feedback"]["breakdown"]["outline"]
    assert body["follow_up_added"] is False
    assert body["state"]["current_question_id"] != first
    assert body["state"]["answered"] == 1


def test_answering_out_of_order_is_a_conflict(client_a: APIClient) -> None:
    data = _start(client_a)
    second = data["questions"][1]["id"]
    response = _answer(client_a, data["id"], second, STRONG)
    assert response.status_code == 409
    assert "not_current_question" in str(response.json())


def test_answering_the_same_question_twice_is_a_conflict(client_a: APIClient) -> None:
    data = _start(client_a)
    first = data["current_question_id"]
    assert _answer(client_a, data["id"], first, STRONG).status_code == 201
    again = _answer(client_a, data["id"], first, STRONG)
    assert again.status_code == 409
    assert "already_answered" in str(again.json())
    assert InterviewAnswer.objects.filter(question_id=first).count() == 1


def test_a_weak_answer_adds_a_follow_up_right_after_its_question(client_a: APIClient) -> None:
    data = _start(client_a, difficulty="medium")
    first = data["current_question_id"]
    body = _answer(client_a, data["id"], first, WEAK).json()["data"]
    assert body["follow_up_added"] is True
    state = body["state"]
    assert state["total"] == 8
    assert [q["position"] for q in state["questions"]] == list(range(1, 9))
    follow_up = state["questions"][1]
    assert follow_up["is_follow_up"] is True
    assert follow_up["category"] == "follow_up"
    assert follow_up["skill"] == ""
    assert state["current_question_id"] == follow_up["id"]


def test_easy_interviews_never_add_follow_ups(client_a: APIClient) -> None:
    data = _start(client_a, difficulty="easy")
    body = _answer(client_a, data["id"], data["current_question_id"], WEAK).json()["data"]
    assert body["follow_up_added"] is False
    assert body["state"]["total"] == 5


def test_a_follow_up_does_not_get_a_follow_up_of_its_own(client_a: APIClient) -> None:
    data = _start(client_a, difficulty="hard")
    session_id = data["id"]
    body = _answer(client_a, session_id, data["current_question_id"], WEAK).json()["data"]
    follow_up_id = body["state"]["current_question_id"]
    second = _answer(client_a, session_id, follow_up_id, WEAK).json()["data"]
    assert second["follow_up_added"] is False


def test_a_strong_answer_adds_no_follow_up(client_a: APIClient) -> None:
    data = _start(client_a, difficulty="hard")
    first = data["current_question_id"]
    body = _answer(client_a, data["id"], first, STRONG).json()["data"]
    assert body["follow_up_added"] is False
    assert body["state"]["total"] == data["total"] == 9


def test_timer_and_timed_out_flag(client_a: APIClient) -> None:
    data = _start(client_a, difficulty="hard")  # 90 second limit
    slow = _answer(client_a, data["id"], data["current_question_id"], STRONG, elapsed_seconds=95)
    assert slow.json()["data"]["feedback"]["breakdown"]["timed_out"] is True
    assert slow.json()["data"]["state"]["time_limit_seconds"] == 90
    quick = _answer(
        client_a,
        data["id"],
        slow.json()["data"]["state"]["current_question_id"],
        STRONG,
        elapsed_seconds=30,
    )
    assert quick.json()["data"]["feedback"]["breakdown"]["timed_out"] is False


def test_elapsed_time_outside_the_range_is_refused_and_nothing_is_stored(
    client_a: APIClient,
) -> None:
    data = _start(client_a)
    response = _answer(
        client_a, data["id"], data["current_question_id"], STRONG, elapsed_seconds=3601
    )
    assert response.status_code == 400
    assert not InterviewAnswer.objects.filter(question_id=data["current_question_id"]).exists()


def test_voice_and_typed_answers_with_the_same_text_score_the_same(client_a: APIClient) -> None:
    typed = _start(client_a)
    spoken = _start(client_a)
    typed_body = _answer(
        client_a, typed["id"], typed["current_question_id"], STRONG, input_mode="text"
    ).json()["data"]
    spoken_body = _answer(
        client_a, spoken["id"], spoken["current_question_id"], STRONG, input_mode="voice"
    ).json()["data"]
    assert typed_body["feedback"]["score"] == spoken_body["feedback"]["score"]
    assert (
        typed_body["feedback"]["breakdown"]["dimensions"]
        == spoken_body["feedback"]["breakdown"]["dimensions"]
    )
    stored = InterviewAnswer.objects.get(question_id=spoken["current_question_id"])
    assert stored.input_mode == "voice"


# ---------- completion, feedback and state recovery ----------


def test_completed_interviews_refuse_more_answers_and_completing_again(client_a: APIClient) -> None:
    data = _start(client_a)
    done = client_a.post(f"{API}/interviews/{data['id']}/complete/", format="json")
    assert done.status_code == 200
    assert done.json()["data"]["status"] == "completed"
    late = _answer(client_a, data["id"], data["current_question_id"], STRONG)
    assert late.status_code == 409
    assert "interview_completed" in str(late.json())
    again = client_a.post(f"{API}/interviews/{data['id']}/complete/", format="json")
    assert again.status_code == 409


def test_state_lets_a_reloaded_page_resume_where_it_left_off(client_a: APIClient) -> None:
    data = _start(client_a)
    _answer(client_a, data["id"], data["current_question_id"], STRONG)
    resumed = _state(client_a, data["id"])
    assert resumed["answered"] == 1
    assert resumed["current_question_id"] == data["questions"][1]["id"]
    assert resumed["status"] == "in_progress"


def test_feedback_report_lists_each_question_with_its_transcript(client_a: APIClient) -> None:
    data = _start(client_a)
    _answer(client_a, data["id"], data["current_question_id"], STRONG)
    client_a.post(f"{API}/interviews/{data['id']}/complete/", format="json")
    report = client_a.get(f"{API}/interviews/{data['id']}/feedback/").json()["data"]
    assert report["status"] == "completed"
    assert report["answered"] == 1
    assert report["questions_total"] == 7
    first = report["items"][0]
    assert first["transcript"] == STRONG
    assert first["score"] is not None and first["dimensions"]
    assert first["outline"]
    assert report["items"][1]["answered"] is False
    assert "not a judgement" in report["disclaimer"]
    assert report["average_score"] == first["score"]


def test_feedback_for_a_fresh_interview_has_no_average(client_a: APIClient) -> None:
    data = _start(client_a)
    report = client_a.get(f"{API}/interviews/{data['id']}/feedback/").json()["data"]
    assert report["average_score"] is None and report["answered"] == 0


# ---------- deletion, history and ownership ----------


def test_deleting_the_transcript_removes_answers_questions_and_feedback(
    client_a: APIClient,
) -> None:
    data = _start(client_a)
    _answer(client_a, data["id"], data["current_question_id"], STRONG)
    response = client_a.delete(f"{API}/interviews/{data['id']}/transcript/")
    assert response.status_code == 200
    state = response.json()["data"]
    assert state["transcript_deleted"] is True
    assert state["status"] == "completed"
    assert state["total"] == 0
    assert not InterviewAnswer.objects.filter(question__session_id=data["id"]).exists()
    assert not InterviewQuestion.objects.filter(session_id=data["id"]).exists()
    report = client_a.get(f"{API}/interviews/{data['id']}/feedback/").json()["data"]
    assert report["transcript_deleted"] is True and report["answered"] == 0
    assert InterviewSession.objects.filter(pk=data["id"]).exists()


def test_history_lists_sessions_newest_first_with_analytics(client_a: APIClient) -> None:
    older = _start(client_a, role_title="Older role")
    _answer(client_a, older["id"], older["current_question_id"], STRONG)
    client_a.post(f"{API}/interviews/{older['id']}/complete/", format="json")
    newer = _start(client_a, role_title="Newer role", interview_type="hr")
    _answer(client_a, newer["id"], newer["current_question_id"], STRONG)
    client_a.post(f"{API}/interviews/{newer['id']}/complete/", format="json")

    body = client_a.get(f"{API}/interviews/history/").json()["data"]
    titles = [row["role_title"] for row in body["sessions"]]
    assert titles == ["Newer role", "Older role"]
    analytics = body["analytics"]
    assert analytics["completed_count"] == 2
    assert len(analytics["trend"]) == 2
    assert analytics["average_score"] is not None
    assert set(analytics["dimensions"]) == {
        "relevance",
        "technical_coverage",
        "completeness",
        "clarity",
    }


def test_history_shows_deleted_transcripts_without_scores(client_a: APIClient) -> None:
    data = _start(client_a)
    _answer(client_a, data["id"], data["current_question_id"], STRONG)
    client_a.delete(f"{API}/interviews/{data['id']}/transcript/")
    row = client_a.get(f"{API}/interviews/history/").json()["data"]["sessions"][0]
    assert row["transcript_deleted"] is True
    assert row["average_score"] is None
    assert row["answered"] == 0


def test_history_is_private_to_each_user(client_a: APIClient, client_b: APIClient) -> None:
    _start(client_a)
    assert client_b.get(f"{API}/interviews/history/").json()["data"]["sessions"] == []


def test_other_users_get_not_found_on_every_practice_endpoint(
    client_a: APIClient, client_b: APIClient
) -> None:
    data = _start(client_a)
    sid = data["id"]
    qid = data["current_question_id"]
    assert client_b.get(f"{API}/interviews/{sid}/").status_code == 404
    assert client_b.get(f"{API}/interviews/{sid}/feedback/").status_code == 404
    assert _answer(client_b, sid, qid, STRONG).status_code == 404
    assert client_b.post(f"{API}/interviews/{sid}/complete/", format="json").status_code == 404
    assert client_b.delete(f"{API}/interviews/{sid}/transcript/").status_code == 404


def test_a_question_from_another_interview_is_not_found(client_a: APIClient) -> None:
    first = _start(client_a)
    second = _start(client_a)
    response = _answer(client_a, second["id"], first["current_question_id"], STRONG)
    assert response.status_code == 404
    assert InterviewAnswer.objects.count() == 0
