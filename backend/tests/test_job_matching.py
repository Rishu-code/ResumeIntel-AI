"""Job matching: extraction, deterministic scoring, evidence matrix, API and ownership."""

from __future__ import annotations

from typing import Any

from rest_framework.test import APIClient

from apps.jobs.matching.job_profile import extract_profile
from apps.jobs.matching.matcher import DISCLAIMER, match_text
from apps.jobs.models import JobDescription, JobMatch
from apps.resumes.models import Resume, ResumeVersion

API = "/api/v1"

JD_TEXT = """About the role
We are hiring a backend engineer.

Requirements
- 3+ years of experience with Python and Django
- Strong PostgreSQL and Docker skills
- Bachelor's degree in computer science
- AWS certified solutions architect

Preferred
- Kubernetes or Celery experience
- Nice to have: React

Responsibilities
- Build and maintain REST APIs
"""

RESUME = """Jane Example
Backend developer
Experience
- Built Django REST APIs for 4 years of experience in backend services
- Operated PostgreSQL databases and Docker images for deployments
Education
- Bachelor of Science in Computer Science
Skills: Python, Flask, Redis
"""

RESUME_NO_YEARS = """Sam Sample
Experience
- Built Python tools with PostgreSQL
Education
- Diploma in IT
"""


def _data(response: Any) -> Any:
    return response.json()["data"]


def _version(resume: Resume, user: Any, text: str, number: int = 1) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=number,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=text,
        created_by=user,
    )


# --- extraction ---------------------------------------------------------------


def test_extraction_reads_sections_and_keeps_source_lines() -> None:
    profile = extract_profile("Backend engineer", JD_TEXT)
    required = {i.text for i in profile.required_skills}
    preferred = {i.text for i in profile.preferred_skills}
    assert {"python", "django", "postgresql", "docker"} <= required
    assert "kubernetes" in preferred and "celery" in preferred and "react" in preferred
    assert "react" not in required
    assert profile.min_years == 3
    assert profile.degree_level == "bachelor"
    assert profile.certifications[0].text == "aws certified solutions architect"
    assert [r.text for r in profile.responsibilities] == ["Build and maintain REST APIs"]
    assert profile.required_skills[0].source_line == 4


def test_about_the_role_heading_is_not_treated_as_a_responsibility() -> None:
    profile = extract_profile("Backend engineer", JD_TEXT)
    assert all("hiring" not in r.text for r in profile.responsibilities)


def test_certification_does_not_create_an_extra_aws_skill_when_only_cert_is_named() -> None:
    profile = extract_profile("Cloud", "Requirements\n- AWS certified solutions architect\n")
    assert "aws" not in {i.text for i in profile.required_skills}


# --- deterministic scoring ----------------------------------------------------


def test_match_reports_met_transferable_and_missing_with_evidence() -> None:
    result = match_text("Backend engineer", JD_TEXT, RESUME)
    rows = {r["requirement"]: r for r in result["evidence_matrix"]}
    assert rows["django"]["status"] == "met"
    assert "Django REST APIs" in rows["django"]["resume_evidence"]
    assert rows["django"]["source_line"] == 4
    assert rows["postgresql"]["status"] == "met"
    assert rows["aws certified solutions architect"]["status"] == "missing"
    # Docker is in the resume and shares a transferable group with Kubernetes.
    assert rows["kubernetes"]["status"] == "transferable"
    assert rows["react"]["status"] == "missing"
    assert rows["3+ years of experience"]["status"] == "met"
    assert result["missing_required_skills"] == []
    assert result["missing_certifications"] == ["aws certified solutions architect"]
    assert result["missing_preferred_skills"] == ["celery", "react"]


def test_transferable_skill_counts_only_within_its_group() -> None:
    jd = "Requirements\n- Flask experience\n- Go programming\n"
    result = match_text("API dev", jd, "Experience\n- Built services with Django\n")
    rows = {r["requirement"]: r for r in result["evidence_matrix"]}
    assert rows["flask"]["status"] == "transferable"
    assert rows["go"]["status"] == "missing"
    assert result["transferable_skills"] == [{"skill": "flask", "via": ["django"]}]


def test_missing_experience_statement_is_uncertain_not_invented() -> None:
    result = match_text("Backend engineer", JD_TEXT, RESUME_NO_YEARS)
    rows = {r["requirement"]: r for r in result["evidence_matrix"]}
    assert rows["3+ years of experience"]["status"] == "uncertain"
    assert rows["bachelor degree"]["status"] == "missing"
    assert any("years" in u["requirement"] for u in result["uncertain_requirements"])


def test_no_skill_is_credited_when_resume_does_not_name_it() -> None:
    result = match_text("Backend engineer", JD_TEXT, "Experience\n- Wrote essays\n")
    assert result["matched_skills"] == []
    assert result["score"] is not None and result["score"] < 20


def test_scores_are_fixed_rules_with_no_llm_and_carry_the_disclaimer() -> None:
    first = match_text("Backend engineer", JD_TEXT, RESUME)
    second = match_text("Backend engineer", JD_TEXT, RESUME)
    assert first == second
    assert first["methodology"]["llm_used"] is False
    assert first["methodology"]["protected_characteristics"] == "not_scored"
    assert first["methodology"]["semantic_similarity"] == "not_enabled"
    assert first["disclaimer"] == DISCLAIMER
    assert "not a probability of being hired" in first["disclaimer"]
    assert 0 <= first["score"] <= 100


def test_empty_job_has_no_score_rather_than_a_fake_one() -> None:
    result = match_text("Role", "Thanks for reading.\n", RESUME)
    assert result["score"] is None
    assert result["confidence"] == 0.0


# --- API ----------------------------------------------------------------------


def _job(client: APIClient, title: str = "Backend engineer") -> str:
    response = client.post(
        f"{API}/jobs/",
        {"title": title, "company": "Example Co", "raw_text": JD_TEXT},
        format="json",
    )
    assert response.status_code == 201, response.content
    return _data(response)["id"]


def test_jobs_paths_create_list_get_patch_delete(client_a: APIClient) -> None:
    job_id = _job(client_a)
    listing = _data(client_a.get(f"{API}/jobs/"))
    assert len(listing) == 1
    patched = client_a.patch(f"{API}/jobs/{job_id}/", {"title": "Senior engineer"}, format="json")
    assert patched.status_code == 200
    assert _data(patched)["title"] == "Senior engineer"
    assert client_a.delete(f"{API}/jobs/{job_id}/").status_code == 204


def test_match_endpoint_scores_and_stores_result(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    version = _version(resume_a, user_a, RESUME)
    job_id = _job(client_a)
    response = client_a.post(
        f"{API}/jobs/match/",
        {"job": job_id, "resume_version": str(version.pk)},
        format="json",
    )
    assert response.status_code == 201, response.content
    data = _data(response)
    assert data["status"] == "completed"
    assert data["score"] is not None
    assert data["rubric_version"] == "1.0.0"
    assert data["result"]["methodology"]["llm_used"] is False
    assert data["result"]["disclaimer"] == DISCLAIMER

    detail = _data(client_a.get(f"{API}/jobs/matches/{data['id']}/"))
    assert detail["result"]["evidence_matrix"]
    assert len(_data(client_a.get(f"{API}/jobs/matches/"))) == 1


def test_rerunning_a_match_replaces_the_row(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    version = _version(resume_a, user_a, RESUME)
    job_id = _job(client_a)
    body = {"job": job_id, "resume_version": str(version.pk)}
    client_a.post(f"{API}/job-matches/", body, format="json")
    client_a.post(f"{API}/job-matches/", body, format="json")
    assert JobMatch.objects.filter(job_id=job_id).count() == 1


def test_compare_ranks_jobs_best_first(client_a: APIClient, resume_a: Resume, user_a: Any) -> None:
    version = _version(resume_a, user_a, RESUME)
    strong = _job(client_a, "Backend")
    other = client_a.post(
        f"{API}/jobs/",
        {"title": "Systems", "raw_text": "Requirements\n- Go and Rust experience\n"},
        format="json",
    )
    weak = _data(other)["id"]
    response = client_a.post(
        f"{API}/jobs/compare/",
        {"job_ids": [weak, strong], "resume_version": str(version.pk)},
        format="json",
    )
    assert response.status_code == 201, response.content
    rows = _data(response)["rows"]
    assert [row["job_id"] for row in rows] == [strong, weak]
    assert rows[0]["score"] > rows[1]["score"]
    assert rows[0]["disclaimer"] == DISCLAIMER
    assert "missing_required_skills" in rows[0]
    assert rows[0]["experience_alignment"] in {"met", "missing", "uncertain"}


def test_compare_needs_at_least_two_jobs(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    version = _version(resume_a, user_a, RESUME)
    job_id = _job(client_a)
    response = client_a.post(
        f"{API}/jobs/compare/",
        {"job_ids": [job_id], "resume_version": str(version.pk)},
        format="json",
    )
    assert response.status_code == 400


def test_other_users_jobs_and_matches_are_not_visible(
    client_a: APIClient, client_b: APIClient, resume_a: Resume, user_a: Any
) -> None:
    version = _version(resume_a, user_a, RESUME)
    job_id = _job(client_a)
    match = client_a.post(
        f"{API}/jobs/match/", {"job": job_id, "resume_version": str(version.pk)}, format="json"
    )
    match_id = _data(match)["id"]
    assert client_b.get(f"{API}/jobs/{job_id}/").status_code == 404
    assert client_b.get(f"{API}/jobs/matches/{match_id}/").status_code == 404
    assert _data(client_b.get(f"{API}/jobs/matches/")) == []
    # Another user cannot match their own resume against this job: the job is not theirs.
    denied = client_b.post(
        f"{API}/jobs/match/", {"job": job_id, "resume_version": str(version.pk)}, format="json"
    )
    assert denied.status_code == 400
    compare = client_b.post(
        f"{API}/jobs/compare/",
        {"job_ids": [job_id, job_id], "resume_version": str(version.pk)},
        format="json",
    )
    assert compare.status_code == 400
    assert JobDescription.objects.filter(pk=job_id).exists()


def test_anonymous_requests_are_rejected(anon_client: APIClient) -> None:
    assert anon_client.get(f"{API}/jobs/").status_code in {401, 403}
    assert anon_client.get(f"{API}/jobs/matches/").status_code in {401, 403}
    assert anon_client.post(f"{API}/jobs/compare/", {}, format="json").status_code in {401, 403}
