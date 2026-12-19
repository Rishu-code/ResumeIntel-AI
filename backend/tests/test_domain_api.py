"""API behaviour: response envelope, auth, cross-user isolation, filtering and throttling config."""

from __future__ import annotations

import re
from datetime import timedelta
from typing import Any

import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.analysis.models import ResumeAnalysis
from apps.blog.models import BlogPost
from apps.jobs.models import JobDescription
from apps.notifications.models import Notification
from apps.resumes.models import Resume, ResumeVersion
from apps.subscriptions.models import UsageRecord
from core.retention import purge_expired

pytestmark = pytest.mark.django_db

API = "/api/v1"


def _data(response: Any) -> Any:
    return response.json()["data"]


# --- Accounts -----------------------------------------------------------------


def test_register_login_and_me_round_trip(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        response = anon_client.post(
            f"{API}/auth/register/",
            {
                "email": "New.User@Example.test",
                "password": "a-long-enough-pass-1",
                "display_name": "New",
            },
            format="json",
        )
    assert response.status_code == 201
    assert _data(response)["email"] == "new.user@example.test"
    assert "password" not in response.json()["data"]

    # Unverified accounts cannot log in yet.
    blocked = anon_client.post(
        f"{API}/auth/login/",
        {"email": "new.user@example.test", "password": "a-long-enough-pass-1"},
        format="json",
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "email_not_verified"

    # The verification link is in the outbox (locmem backend under pytest).
    body = mail.outbox[-1].body
    token = re.search(r"token=([^\s]+)", body).group(1)
    verified = anon_client.post(f"{API}/auth/verify-email/", {"token": token}, format="json")
    assert verified.status_code == 200

    login = anon_client.post(
        f"{API}/auth/login/",
        {"email": "new.user@example.test", "password": "a-long-enough-pass-1"},
        format="json",
    )
    assert login.status_code == 200

    me = anon_client.get(f"{API}/auth/me/")
    assert me.status_code == 200
    assert _data(me)["display_name"] == "New"

    patched = anon_client.patch(f"{API}/auth/me/", {"headline": "Engineer"}, format="json")
    assert _data(patched)["email"] == "new.user@example.test"


def test_login_with_wrong_password_returns_error_envelope(
    anon_client: APIClient, user_a: Any
) -> None:
    response = anon_client.post(
        f"{API}/auth/login/",
        {"email": user_a.email, "password": "wrong-password-123"},
        format="json",
    )
    # Session auth has no authenticate_header, so DRF answers AuthenticationFailed with 403.
    assert response.status_code == 403
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == "authentication_failed"
    assert "wrong-password" not in str(body)


def test_weak_password_is_rejected_with_field_detail(anon_client: APIClient) -> None:
    response = anon_client.post(
        f"{API}/auth/register/",
        {"email": "weak@example.test", "password": "password123"},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_duplicate_email_is_rejected(anon_client: APIClient, user_a: Any) -> None:
    response = anon_client.post(
        f"{API}/auth/register/",
        {"email": user_a.email, "password": "a-long-enough-pass-1"},
        format="json",
    )
    assert response.status_code == 400


def test_protected_endpoints_reject_anonymous_callers(anon_client: APIClient) -> None:
    for path in [
        "/resumes/",
        "/analyses/",
        "/notifications/",
        "/chat/conversations/",
        "/payments/",
        "/feedback/",
    ]:
        response = anon_client.get(f"{API}{path}")
        assert response.status_code in (401, 403), path
        assert response.json()["error"]["code"] == "not_authenticated", path


def test_password_is_never_returned(client_a: APIClient) -> None:
    assert "password" not in client_a.get(f"{API}/auth/me/").content.decode()


# --- Envelope, errors and pagination -----------------------------------------


def test_success_responses_use_the_data_envelope(client_a: APIClient, resume_a: Resume) -> None:
    body = client_a.get(f"{API}/resumes/{resume_a.pk}/").json()
    assert set(body) == {"data", "meta"}
    assert body["data"]["title"] == "Alice resume"


def test_list_responses_include_pagination_meta(client_a: APIClient, user_a: Any) -> None:
    for index in range(3):
        Resume.objects.create(owner=user_a, title=f"Resume {index}")
    body = client_a.get(f"{API}/resumes/", {"page_size": 2}).json()
    assert len(body["data"]) == 2
    pagination = body["meta"]["pagination"]
    assert pagination["count"] == 3
    assert pagination["page_size"] == 2
    assert pagination["total_pages"] == 2
    assert pagination["next"] is not None


def test_page_size_is_capped(client_a: APIClient) -> None:
    body = client_a.get(f"{API}/resumes/", {"page_size": 500}).json()
    assert body["meta"]["pagination"]["page_size"] == 100


def test_validation_errors_use_the_error_envelope(client_a: APIClient) -> None:
    response = client_a.post(f"{API}/resumes/", {"title": ""}, format="json")
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert "title" in error["details"]
    assert set(error) == {"code", "message", "details", "request_id"}


def test_search_ordering_and_filtering(client_a: APIClient, user_a: Any) -> None:
    Resume.objects.create(owner=user_a, title="Backend engineer draft")
    Resume.objects.create(owner=user_a, title="Data analyst draft")
    found = _data(client_a.get(f"{API}/resumes/", {"search": "backend"}))
    assert [item["title"] for item in found] == ["Backend engineer draft"]
    ordered = _data(client_a.get(f"{API}/resumes/", {"ordering": "title"}))
    titles = [item["title"] for item in ordered]
    assert titles == sorted(titles)


# --- Cross-user isolation -----------------------------------------------------


def test_other_users_resume_is_invisible(client_b: APIClient, resume_a: Resume) -> None:
    assert client_b.get(f"{API}/resumes/{resume_a.pk}/").status_code == 404
    assert (
        client_b.patch(
            f"{API}/resumes/{resume_a.pk}/", {"title": "Hijacked"}, format="json"
        ).status_code
        == 404
    )
    assert client_b.delete(f"{API}/resumes/{resume_a.pk}/").status_code == 404
    listed = _data(client_b.get(f"{API}/resumes/"))
    assert all(item["id"] != str(resume_a.pk) for item in listed)
    resume_a.refresh_from_db()
    assert resume_a.title == "Alice resume"


def test_other_users_versions_and_sections_are_invisible(
    client_b: APIClient, version_a: ResumeVersion
) -> None:
    assert client_b.get(f"{API}/resume-versions/{version_a.pk}/").status_code == 404
    listed = _data(client_b.get(f"{API}/resume-versions/"))
    assert listed == []
    assert _data(client_b.get(f"{API}/resume-sections/")) == []


def test_cannot_reference_another_users_resume_version(
    client_b: APIClient, version_a: ResumeVersion
) -> None:
    response = client_b.post(
        f"{API}/analyses/", {"resume_version": str(version_a.pk)}, format="json"
    )
    assert response.status_code == 400
    assert "resume_version" in response.json()["error"]["details"]
    assert ResumeAnalysis.objects.count() == 0


def test_cannot_attach_another_users_job_to_an_analysis(
    client_a: APIClient, client_b: APIClient, user_b: Any, version_a: ResumeVersion
) -> None:
    foreign_job = JobDescription.objects.create(owner=user_b, title="Bob role", raw_text="Text")
    response = client_a.post(
        f"{API}/analyses/",
        {"resume_version": str(version_a.pk), "target_job": str(foreign_job.pk)},
        format="json",
    )
    assert response.status_code == 400
    assert "target_job" in response.json()["error"]["details"]


def test_other_users_notifications_cannot_be_read_or_changed(
    client_b: APIClient, user_a: Any
) -> None:
    note = Notification.objects.create(owner=user_a, title="Alice only")
    assert client_b.get(f"{API}/notifications/{note.pk}/").status_code == 404
    assert (
        client_b.patch(
            f"{API}/notifications/{note.pk}/", {"is_read": True}, format="json"
        ).status_code
        == 404
    )
    note.refresh_from_db()
    assert note.read_at is None


def test_other_users_usage_and_payments_are_invisible(client_b: APIClient, user_a: Any) -> None:
    UsageRecord.objects.create(
        owner=user_a, feature="job_match", period_start="2026-12-01", count=4
    )
    assert _data(client_b.get(f"{API}/usage/")) == []


# --- Resume flows -------------------------------------------------------------


def test_resume_create_version_and_soft_delete(client_a: APIClient, resume_a: Resume) -> None:
    created = client_a.post(f"{API}/resumes/", {"title": "Second resume"}, format="json")
    assert created.status_code == 201
    resume_id = _data(created)["id"]

    version = client_a.post(
        f"{API}/resume-versions/",
        {
            "resume": resume_id,
            "source": "pasted_text",
            "content_text": "Pasted text for the second resume.",
            "sections_input": [{"kind": "summary", "heading": "Summary", "body": "Short summary."}],
        },
        format="json",
    )
    assert version.status_code == 201
    assert _data(version)["version_number"] == 1
    assert len(_data(version)["sections"]) == 1

    second = client_a.post(
        f"{API}/resume-versions/",
        {"resume": resume_id, "source": "manual_edit", "content_text": "Edited text."},
        format="json",
    )
    assert _data(second)["version_number"] == 2

    assert (
        client_a.patch(
            f"{API}/resume-versions/{_data(second)['id']}/", {"content_text": "x"}, format="json"
        ).status_code
        == 405
    )
    assert client_a.delete(f"{API}/resume-versions/{_data(second)['id']}/").status_code == 405

    deleted = client_a.delete(f"{API}/resumes/{resume_id}/")
    assert deleted.status_code == 204
    assert client_a.get(f"{API}/resumes/{resume_id}/").status_code == 404
    assert Resume.all_objects.get(pk=resume_id).deleted_at is not None


def test_duplicate_resume_title_is_rejected_by_the_api(
    client_a: APIClient, resume_a: Resume
) -> None:
    response = client_a.post(f"{API}/resumes/", {"title": resume_a.title}, format="json")
    assert response.status_code == 400
    assert "title" in response.json()["error"]["details"]


def test_analysis_runs_scoring_and_stores_results(
    client_a: APIClient, version_a: ResumeVersion
) -> None:
    response = client_a.post(
        f"{API}/analyses/", {"resume_version": str(version_a.pk)}, format="json"
    )
    assert response.status_code == 201
    data = _data(response)
    assert data["status"] == "completed"
    assert data["score"]["overall"] >= 0
    assert data["issues"]
    assert data["recommendations"] is not None
    assert UsageRecord.objects.filter(
        owner=version_a.resume.owner, feature="resume_analysis"
    ).exists()


def test_analysis_endpoint_is_scoped_for_throttling(settings: Any) -> None:
    from apps.analysis.views import ResumeAnalysisViewSet

    assert ResumeAnalysisViewSet.throttle_scope == "analysis"
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["analysis"] == "30/hour"


# --- Jobs, interviews, chat and gating ---------------------------------------


def test_job_description_create_with_requirements(client_a: APIClient) -> None:
    response = client_a.post(
        f"{API}/job-descriptions/",
        {
            "title": "Backend engineer",
            "company": "Example Co",
            "raw_text": "We use Django and PostgreSQL.",
            "requirements_input": [{"text": "Django", "is_required": True}, {"text": "PostgreSQL"}],
        },
        format="json",
    )
    assert response.status_code == 201
    data = _data(response)
    assert [item["text"] for item in data["requirements"]] == ["Django", "PostgreSQL"]
    assert [item["position"] for item in data["requirements"]] == [1, 2]


def test_chat_stores_only_user_messages(client_a: APIClient) -> None:
    conversation = _data(
        client_a.post(f"{API}/chat/conversations/", {"title": "Chat"}, format="json")
    )
    message = client_a.post(
        f"{API}/chat/messages/",
        {"conversation": conversation["id"], "content": "Hello"},
        format="json",
    )
    assert message.status_code == 201
    assert _data(message)["role"] == "user"
    history = _data(client_a.get(f"{API}/chat/messages/", {"conversation": conversation["id"]}))
    assert [item["role"] for item in history] == ["user"]


def test_github_analysis_is_disabled_until_the_feature_flag_is_on(
    client_a: APIClient, settings: Any
) -> None:
    settings.FEATURE_GITHUB_ANALYSIS = False
    response = client_a.post(
        f"{API}/github-analyses/", {"username": "octocat", "consent": True}, format="json"
    )
    assert response.status_code == 403
    assert response.json()["error"]["message"] == "GitHub analysis is not available yet."


def test_github_analysis_requires_consent_when_enabled(client_a: APIClient, settings: Any) -> None:
    settings.FEATURE_GITHUB_ANALYSIS = True
    response = client_a.post(
        f"{API}/github-analyses/", {"username": "octocat", "consent": False}, format="json"
    )
    assert response.status_code == 400
    assert "consent" in response.json()["error"]["details"]


def test_interview_session_lifecycle(client_a: APIClient) -> None:
    session = _data(
        client_a.post(
            f"{API}/interview-sessions/", {"role_title": "Backend engineer"}, format="json"
        )
    )
    started = client_a.post(f"{API}/interview-sessions/{session['id']}/start/")
    assert _data(started)["status"] == "in_progress"
    again = client_a.post(f"{API}/interview-sessions/{session['id']}/start/")
    assert again.status_code == 400
    assert (
        _data(client_a.post(f"{API}/interview-sessions/{session['id']}/complete/"))["status"]
        == "completed"
    )


def test_interview_answer_is_stored_once_per_question(client_a: APIClient, user_a: Any) -> None:
    from apps.interviews.models import InterviewQuestion, InterviewSession

    session = InterviewSession.objects.create(owner=user_a, role_title="Role")
    question = InterviewQuestion.objects.create(
        session=session, position=1, text="Tell me about a project."
    )
    first = client_a.post(
        f"{API}/interview-answers/",
        {"question": str(question.pk), "text": "I built a tool."},
        format="json",
    )
    assert first.status_code == 201
    assert _data(first)["word_count"] == 4
    second = client_a.post(
        f"{API}/interview-answers/", {"question": str(question.pk), "text": "Again."}, format="json"
    )
    assert second.status_code == 400


def test_notifications_can_be_marked_read_but_not_created(client_a: APIClient, user_a: Any) -> None:
    note = Notification.objects.create(owner=user_a, title="Ready")
    marked = client_a.patch(f"{API}/notifications/{note.pk}/", {"is_read": True}, format="json")
    assert _data(marked)["is_read"] is True
    assert (
        client_a.post(f"{API}/notifications/", {"title": "Injected"}, format="json").status_code
        == 405
    )


def test_feedback_is_stored_for_the_sender_only(client_a: APIClient, client_b: APIClient) -> None:
    created = client_a.post(
        f"{API}/feedback/", {"category": "idea", "message": "Make it faster."}, format="json"
    )
    assert created.status_code == 201
    assert _data(client_b.get(f"{API}/feedback/")) == []


# --- Public content -----------------------------------------------------------


def test_draft_blog_posts_are_not_public(anon_client: APIClient) -> None:
    from django.utils import timezone

    BlogPost.objects.create(title="Secret draft", slug="secret-draft", status=BlogPost.Status.DRAFT)
    BlogPost.objects.create(
        title="Live post",
        slug="live-post",
        status=BlogPost.Status.PUBLISHED,
        published_at=timezone.now(),
    )
    listed = _data(anon_client.get(f"{API}/blog/posts/"))
    assert [item["slug"] for item in listed] == ["live-post"]
    assert anon_client.get(f"{API}/blog/posts/secret-draft/").status_code == 404
    assert anon_client.get(f"{API}/blog/posts/live-post/").status_code == 200


def test_public_endpoints_allow_anonymous_reads(anon_client: APIClient) -> None:
    assert anon_client.get(f"{API}/skills/").status_code == 200
    assert anon_client.get(f"{API}/seo/pages/").status_code == 200
    assert anon_client.get(f"{API}/seo/redirects/").status_code == 200


def test_public_write_attempts_are_refused(client_a: APIClient) -> None:
    assert client_a.post(f"{API}/skills/", {"name": "X"}, format="json").status_code == 405
    assert client_a.post(f"{API}/blog/posts/", {"title": "X"}, format="json").status_code == 405


# --- Health stays plain JSON, docs are served ---------------------------------


def test_health_probe_keeps_plain_json(anon_client: APIClient) -> None:
    body = anon_client.get("/healthz/").json()
    assert "data" not in body
    assert body["status"] == "ok"


def test_openapi_schema_and_docs_are_served(anon_client: APIClient) -> None:
    assert anon_client.get(f"{API}/schema/").status_code == 200
    assert anon_client.get(f"{API}/docs/").status_code == 200
    assert anon_client.get(f"{API}/redoc/").status_code == 200


# --- Retention ----------------------------------------------------------------


def test_retention_report_is_a_dry_run_by_default(user_a: Any, settings: Any) -> None:
    from django.utils import timezone

    note = Notification.objects.create(owner=user_a, title="Old read")
    Notification.objects.filter(pk=note.pk).update(read_at=timezone.now() - timedelta(days=200))
    report = {item.name: item.count for item in purge_expired(dry_run=True)}
    assert report["notifications_read"] == 1
    assert Notification.objects.filter(pk=note.pk).exists()


def test_retention_execute_removes_only_expired_read_notifications(user_a: Any) -> None:
    from django.utils import timezone

    old_read = Notification.objects.create(owner=user_a, title="Old read")
    Notification.objects.filter(pk=old_read.pk).update(read_at=timezone.now() - timedelta(days=200))
    unread_old = Notification.objects.create(owner=user_a, title="Old unread")
    Notification.objects.filter(pk=unread_old.pk).update(
        created_at=timezone.now() - timedelta(days=400)
    )

    purge_expired(dry_run=False)

    assert not Notification.objects.filter(pk=old_read.pk).exists()
    assert Notification.objects.filter(pk=unread_old.pk).exists()


def test_retention_removes_soft_deleted_resumes_after_the_window(user_a: Any) -> None:
    from django.utils import timezone

    resume = Resume.objects.create(owner=user_a, title="Gone")
    resume.soft_delete()
    Resume.all_objects.filter(pk=resume.pk).update(deleted_at=timezone.now() - timedelta(days=60))
    purge_expired(dry_run=False)
    assert not Resume.all_objects.filter(pk=resume.pk).exists()
