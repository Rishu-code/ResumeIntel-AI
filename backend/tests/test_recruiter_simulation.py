"""AI recruiter simulation (Phase 18): five viewpoints, fixed-rule feedback, and the rules that
keep it a practice simulation rather than a hiring decision."""

from __future__ import annotations

import json
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.interviews.models import RecruiterSimulation
from apps.interviews.recruiter import DISCLAIMER, MODES, RECRUITER_VERSION, build_simulation
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion

pytestmark = pytest.mark.django_db
API = "/api/v1"

PERSONAL = """Jane Example
Date of birth: 1 January 1990
Age 36, female
Experience
Backend Engineer, Acme Ltd
- Built REST APIs in Django and PostgreSQL, cutting p95 latency by 40% in 2024
- Helped the team with code reviews and onboarding of new joiners
- Led a migration of billing jobs to Celery workers over six months
Skills
Python, Django, PostgreSQL
Education
B.Sc. Computer Science
"""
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
SPARSE = "Jane Example\nI like building things.\n"


@pytest.fixture
def version(user_a: Any) -> ResumeVersion:
    resume = Resume.objects.create(owner=user_a, title="Resume")
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=PERSONAL,
        created_by=user_a,
    )


@pytest.fixture
def job(user_a: Any) -> JobDescription:
    return JobDescription.objects.create(owner=user_a, title="Backend engineer", raw_text=JOB_TEXT)


# ---------- the simulation itself ----------


@pytest.mark.parametrize("mode", list(MODES))
def test_every_mode_returns_the_full_set_of_feedback_sections(mode: str) -> None:
    result = build_simulation(PERSONAL, mode=mode)
    for key in (
        "first_impression",
        "resume_clarity",
        "relevant_qualifications",
        "strengths",
        "potential_concerns",
        "interview_questions",
        "recommended_improvements",
    ):
        assert key in result, key
    assert result["mode"] == mode
    assert result["mode_label"] == MODES[mode]["label"]
    assert result["disclaimer"] == DISCLAIMER
    assert "not an actual hiring decision" in result["disclaimer"]


def test_unknown_mode_is_refused() -> None:
    with pytest.raises(ValueError):
        build_simulation(PERSONAL, mode="made-up")


def test_the_result_never_contains_an_overall_score_or_a_hiring_decision() -> None:
    for mode in MODES:
        result = build_simulation(PERSONAL, mode=mode)
        for key in result:
            assert not any(word in key for word in ("overall", "score", "hire", "decision"))
        text = json.dumps(result).lower().replace(DISCLAIMER.lower(), "")
        assert "hired" not in text and "hire " not in text


def test_without_a_job_the_qualifications_are_not_compared() -> None:
    result = build_simulation(PERSONAL, mode="technical")
    qualifications = result["relevant_qualifications"]
    assert qualifications["job_used"] is False
    assert qualifications["matched"] == []
    assert "No job description was selected" in qualifications["note"]


def test_with_a_job_the_matcher_reports_matched_and_missing_skills(job: JobDescription) -> None:
    result = build_simulation(
        PERSONAL,
        mode="technical",
        job_title=job.title,
        job_raw_text=job.raw_text,
    )
    qualifications = result["relevant_qualifications"]
    assert qualifications["job_used"] is True
    assert "python" in qualifications["matched"]
    assert "docker" in qualifications["missing_required"]
    assert any(q.startswith("The job asks for docker") for q in result["interview_questions"])


def test_metric_concern_points_to_the_bullets_without_a_metric() -> None:
    result = build_simulation(PERSONAL, mode="hiring_manager")
    concern = next(c for c in result["potential_concerns"] if "measurable" in c["text"])
    # Lines 7 and 8 are the two bullets without a number; line 6 has "40%".
    assert concern["lines"] == [7, 8]
    lines = PERSONAL.splitlines()
    assert all("%" not in lines[n - 1] for n in concern["lines"])


def test_section_strength_points_to_no_lines_and_length_points_to_bullets_in_range() -> None:
    result = build_simulation(PERSONAL, mode="hr")
    sections = next(s for s in result["strengths"] if "sections" in s["text"])
    assert sections["lines"] == []  # headings are not bullets, so no bullet line is cited
    length = next(s for s in result["strengths"] if "readable length" in s["text"])
    assert length["lines"] == [6, 7, 8]  # all three bullets are 8 to 30 words


def test_one_bullet_in_three_with_a_metric_is_not_reported_as_a_strength() -> None:
    result = build_simulation(PERSONAL, mode="hiring_manager")
    assert not any("measurable" in s["text"] for s in result["strengths"])


def test_modes_ask_different_questions_about_the_same_resume() -> None:
    technical = build_simulation(PERSONAL, mode="technical")["interview_questions"]
    startup = build_simulation(PERSONAL, mode="startup")["interview_questions"]
    assert technical != startup
    assert any("shipped end to end" in q for q in startup)


def test_personal_details_are_not_read_or_repeated() -> None:
    result = build_simulation(PERSONAL, mode="hr")
    text = json.dumps(result)
    for detail in ("Jane Example", "1990", "Age 36", "female", "Date of birth"):
        assert detail not in text


def test_a_sparse_resume_does_not_crash_and_reports_what_is_missing() -> None:
    result = build_simulation(SPARSE, mode="enterprise")
    assert result["resume_clarity"]["level"] in {"clear", "mixed", "unclear"}
    assert result["potential_concerns"]


def test_signals_are_measurements_of_the_text_and_are_labelled_so() -> None:
    result = build_simulation(PERSONAL, mode="hr")
    assert "not scores of the person" in result["scope_note"]
    assert set(result["signals"]) >= {"structure", "metrics", "length_fit", "page_length"}


def test_the_version_is_recorded() -> None:
    assert (
        build_simulation(PERSONAL, mode="hr")["recruiter_version"] == RECRUITER_VERSION == "1.0.0"
    )


# ---------- API ----------


def test_api_runs_and_stores_a_simulation(
    client_a: APIClient, version: ResumeVersion, user_a: Any
) -> None:
    response = client_a.post(
        f"{API}/recruiter-simulations/",
        {"mode": "startup", "resume_version": str(version.pk)},
        format="json",
    )
    assert response.status_code == 201
    body = response.json()["data"]
    assert body["mode"] == "startup"
    assert body["result"]["disclaimer"] == DISCLAIMER
    assert body["rubric_version"] == RECRUITER_VERSION
    stored = RecruiterSimulation.objects.get(pk=body["id"])
    assert stored.owner_id == user_a.pk


def test_api_refuses_an_unknown_mode_and_another_users_resume(
    client_a: APIClient, client_b: APIClient, version: ResumeVersion
) -> None:
    bad_mode = client_a.post(
        f"{API}/recruiter-simulations/",
        {"mode": "oracle", "resume_version": str(version.pk)},
        format="json",
    )
    assert bad_mode.status_code == 400
    other = client_b.post(
        f"{API}/recruiter-simulations/",
        {"mode": "hr", "resume_version": str(version.pk)},
        format="json",
    )
    assert other.status_code == 400


def test_api_lists_and_deletes_only_the_callers_simulations(
    client_a: APIClient, client_b: APIClient, version: ResumeVersion
) -> None:
    created = client_a.post(
        f"{API}/recruiter-simulations/",
        {"mode": "hr", "resume_version": str(version.pk)},
        format="json",
    ).json()["data"]
    assert client_b.get(f"{API}/recruiter-simulations/").json()["data"] == []
    assert len(client_a.get(f"{API}/recruiter-simulations/").json()["data"]) == 1
    assert client_b.delete(f"{API}/recruiter-simulations/{created['id']}/").status_code == 404
    assert client_a.delete(f"{API}/recruiter-simulations/{created['id']}/").status_code == 204
    assert (
        client_a.patch(
            f"{API}/recruiter-simulations/{created['id']}/", {"mode": "hr"}, format="json"
        ).status_code
        == 405
    )


def test_api_passes_the_job_through_to_the_matcher(
    client_a: APIClient, version: ResumeVersion, job: JobDescription
) -> None:
    body = client_a.post(
        f"{API}/recruiter-simulations/",
        {"mode": "technical", "resume_version": str(version.pk), "job": str(job.pk)},
        format="json",
    ).json()["data"]
    assert body["result"]["relevant_qualifications"]["job_used"] is True
