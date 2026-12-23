"""Cover letters (Phase 15): grounded drafts, the figure check and the final-letter lock."""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.cover_letters.drafting import build_draft, unsupported_figures
from apps.cover_letters.models import CoverLetter
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion

pytestmark = pytest.mark.django_db
API = "/api/v1"

JOB_TEXT = """Backend engineer
Requirements
- 3+ years of experience with Python and Django
- Strong PostgreSQL and Docker skills
"""
RESUME_TEXT = """Jane Example
Experience
- Built the billing API used by 40 teams
- Cut build time by 50% in 2024
Skills
Python, Django, PostgreSQL
"""


@pytest.fixture
def job(user_a: Any) -> JobDescription:
    return JobDescription.objects.create(
        owner=user_a, title="Backend engineer", company="Example Co", raw_text=JOB_TEXT
    )


@pytest.fixture
def version(resume_a: Resume, user_a: Any) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=RESUME_TEXT,
        created_by=user_a,
    )


@pytest.fixture
def letter(user_a: Any, job: JobDescription, version: ResumeVersion) -> CoverLetter:
    return CoverLetter.objects.create(
        owner=user_a, title="Example Co letter", job=job, resume_version=version
    )


def test_the_draft_names_only_skills_the_resume_shows(job: JobDescription) -> None:
    draft = build_draft(
        tone="formal",
        resume_text=RESUME_TEXT,
        job_title=job.title,
        company=job.company,
        job_raw_text=JOB_TEXT,
    )
    body = draft.body.lower()
    assert "python" in body and "postgresql" in body
    assert "docker" not in body  # required by the job, absent from the resume
    assert any("docker" in note.lower() for note in draft.notes)


def test_the_draft_quotes_resume_bullets_unchanged(job: JobDescription) -> None:
    draft = build_draft(
        tone="formal",
        resume_text=RESUME_TEXT,
        job_title=job.title,
        company=job.company,
        job_raw_text=JOB_TEXT,
    )
    assert "Built the billing API used by 40 teams" in draft.body
    assert "Cut build time by 50% in 2024" in draft.body


def test_every_figure_in_the_draft_comes_from_the_sources(job: JobDescription) -> None:
    draft = build_draft(
        tone="professional",
        resume_text=RESUME_TEXT,
        job_title=job.title,
        company=job.company,
        job_raw_text=JOB_TEXT,
    )
    assert unsupported_figures(draft.body, [RESUME_TEXT, JOB_TEXT]) == []
    assert unsupported_figures("We grew 300% last year", [RESUME_TEXT, JOB_TEXT]) == ["300"]


def test_tone_changes_the_opening_and_closing_only(job: JobDescription) -> None:
    formal = build_draft(
        tone="formal",
        resume_text=RESUME_TEXT,
        job_title=job.title,
        company=job.company,
        job_raw_text=JOB_TEXT,
    )
    enthusiastic = build_draft(
        tone="enthusiastic",
        resume_text=RESUME_TEXT,
        job_title=job.title,
        company=job.company,
        job_raw_text=JOB_TEXT,
    )
    assert formal.body.splitlines()[0].startswith("I am writing to apply for the Backend engineer")
    assert enthusiastic.body.splitlines()[0].startswith("I am excited to apply")
    formal_parts = formal.body.split("\n\n")
    enthusiastic_parts = enthusiastic.body.split("\n\n")
    # The grounded paragraphs in the middle are the same for every tone.
    assert formal_parts[1:-2] == enthusiastic_parts[1:-2]
    assert formal_parts[-2] != enthusiastic_parts[-2]


def test_without_a_job_the_letter_is_generic_and_says_so() -> None:
    draft = build_draft(
        tone="formal", resume_text=RESUME_TEXT, job_title=None, company="", job_raw_text=None
    )
    assert "the role" in draft.body
    assert any("generic" in note for note in draft.notes)
    assert draft.claims == []


def test_api_drafts_the_body_and_returns_notes(client_a: APIClient, letter: CoverLetter) -> None:
    response = client_a.post(f"{API}/cover-letters/{letter.pk}/draft/")
    assert response.status_code == 200
    data = response.json()["data"]
    assert "Example Co" in data["body"]
    letter.refresh_from_db()
    assert letter.body == data["body"]


def test_drafting_needs_a_resume_version(
    client_a: APIClient, user_a: Any, job: JobDescription
) -> None:
    bare = CoverLetter.objects.create(owner=user_a, title="No resume", job=job)
    response = client_a.post(f"{API}/cover-letters/{bare.pk}/draft/")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "resume_required"


def test_a_final_letter_cannot_be_redrafted_or_edited(
    client_a: APIClient, letter: CoverLetter
) -> None:
    letter.status = CoverLetter.Status.FINAL
    letter.body = "Approved text"
    letter.save(update_fields=["status", "body"])
    assert client_a.post(f"{API}/cover-letters/{letter.pk}/draft/").status_code == 409
    edit = client_a.patch(f"{API}/cover-letters/{letter.pk}/", {"body": "Changed"}, format="json")
    assert edit.status_code == 400
    letter.refresh_from_db()
    assert letter.body == "Approved text"
    # Moving back to draft is allowed, then edits work again.
    back = client_a.patch(f"{API}/cover-letters/{letter.pk}/", {"status": "draft"}, format="json")
    assert back.status_code == 200
    assert (
        client_a.patch(
            f"{API}/cover-letters/{letter.pk}/", {"body": "Changed"}, format="json"
        ).status_code
        == 200
    )


def test_another_user_cannot_draft_or_see_the_letter(
    client_b: APIClient, letter: CoverLetter
) -> None:
    assert client_b.post(f"{API}/cover-letters/{letter.pk}/draft/").status_code == 404
    assert client_b.get(f"{API}/cover-letters/{letter.pk}/").status_code == 404


def test_another_users_resume_is_refused_as_invalid(
    client_b: APIClient, version: ResumeVersion, user_a: Any
) -> None:
    response = client_b.post(
        f"{API}/cover-letters/",
        {"title": "Mine", "resume_version": str(version.pk)},
        format="json",
    )
    assert response.status_code == 400
