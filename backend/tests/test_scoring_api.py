"""API tests for the resume scoring endpoints: ownership, filters, persistence and disclaimer."""

from __future__ import annotations

from typing import Any

from rest_framework.test import APIClient

from apps.analysis.models import (
    ResumeAnalysis,
    ResumeEvidence,
    ResumeIssue,
    ResumeRecommendation,
    ResumeScore,
)
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion
from tests.test_scoring_rules import STRONG

API = "/api/v1"


def _data(response: Any) -> Any:
    return response.json()["data"]


def _version(resume: Resume, user: Any, text: str = STRONG, number: int = 1) -> ResumeVersion:
    version = ResumeVersion.objects.create(
        resume=resume,
        version_number=number,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=text,
        created_by=user,
    )
    return version


def test_analyze_runs_scoring_and_stores_results(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a)
    response = client_a.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json")
    assert response.status_code == 201
    data = _data(response)
    assert data["status"] == "completed"
    assert data["score"]["overall"] > 0
    assert data["score"]["formula_version"] == "1.0.0"
    assert data["score"]["methodology"]["llm_used"] is False
    assert ResumeScore.objects.filter(analysis_id=data["id"]).exists()
    stored = ResumeIssue.objects.filter(analysis_id=data["id"])
    assert stored.exists()
    assert all(i.issue_id.startswith("ISS-") for i in stored)
    assert ResumeEvidence.objects.filter(analysis_id=data["id"]).exists()


def test_analysis_view_returns_latest_completed(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    assert client_a.get(f"{API}/resumes/{resume_a.pk}/analysis/").status_code == 404
    _version(resume_a, user_a)
    analyze = _data(client_a.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json"))
    response = client_a.get(f"{API}/resumes/{resume_a.pk}/analysis/")
    assert response.status_code == 200
    assert _data(response)["id"] == analyze["id"]


def test_scores_endpoint_contains_breakdown_disclaimer_and_confidence(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    assert client_a.get(f"{API}/resumes/{resume_a.pk}/scores/").status_code == 404
    _version(resume_a, user_a)
    client_a.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json")
    data = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/scores/"))
    assert 0 <= data["overall"] <= 100
    assert 0 <= data["confidence"] <= 100
    assert data["confidence_band"] in {"high", "medium", "low"}
    assert set(data["category_scores"]) >= {
        "ats_compatibility",
        "formatting",
        "grammar",
        "completeness",
    }
    assert "estimates produced by ResumeIntel AI" in data["disclaimer"]
    assert "not results from any employer's" in data["disclaimer"]
    assert data["methodology"]["weights"]["ats_compatibility"] == 20


def test_issues_endpoint_filters_by_severity_and_category(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a, text="EXPERIENCE\n- Helpful person\n- Thing happened here")
    client_a.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json")
    everything = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/issues/"))
    assert everything
    assert {
        "issue_id",
        "severity",
        "category",
        "suggestion",
        "score_impact",
        "evidence_ref",
        "confidence",
    } <= set(everything[0])
    medium = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/issues/", {"severity": "medium"}))
    assert all(item["severity"] == "medium" for item in medium)
    by_category = _data(
        client_a.get(f"{API}/resumes/{resume_a.pk}/issues/", {"category": "grammar"})
    )
    assert all(item["category"] == "grammar" for item in by_category)
    bad = client_a.get(f"{API}/resumes/{resume_a.pk}/issues/", {"severity": "info"})
    assert bad.status_code == 400


def test_recommendations_endpoint(client_a: APIClient, resume_a: Resume, user_a: Any) -> None:
    _version(resume_a, user_a, text="EXPERIENCE\n- Helpful person\n- Thing happened here")
    client_a.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json")
    data = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/recommendations/"))
    assert data
    priorities = [item["priority"] for item in data]
    assert priorities == sorted(priorities)
    assert ResumeRecommendation.objects.filter(
        analysis__resume_version__resume=resume_a
    ).count() == len(data)


def test_analyze_with_target_job_adds_job_categories(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    job = JobDescription.objects.create(
        owner=user_a, title="Python Developer", raw_text="Python and Django engineer for APIs."
    )
    _version(resume_a, user_a)
    data = _data(
        client_a.post(
            f"{API}/resumes/{resume_a.pk}/analyze/", {"target_job": str(job.pk)}, format="json"
        )
    )
    assert data["target_job"] == str(job.pk)
    assert data["score"]["methodology"]["mode"] == "job"
    assert data["score"]["methodology"]["weights"]["keywords"] == 15


def test_analyze_rejects_other_users_job(
    client_a: APIClient, resume_a: Resume, user_a: Any, user_b: Any
) -> None:
    other_job = JobDescription.objects.create(
        owner=user_b, title="Secret role", raw_text="Secret requirements."
    )
    _version(resume_a, user_a)
    response = client_a.post(
        f"{API}/resumes/{resume_a.pk}/analyze/", {"target_job": str(other_job.pk)}, format="json"
    )
    assert response.status_code == 400


def test_analyze_without_version_returns_conflict(client_a: APIClient, resume_a: Resume) -> None:
    response = client_a.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "no_version"


def test_other_users_cannot_read_or_analyse_a_resume(
    client_b: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a)
    assert (
        client_b.post(f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json").status_code == 404
    )
    assert client_b.get(f"{API}/resumes/{resume_a.pk}/issues/").status_code == 404
    assert ResumeAnalysis.objects.count() == 0


def test_anonymous_requests_are_rejected(anon_client: APIClient, resume_a: Resume) -> None:
    for path in ("analysis", "scores", "issues", "recommendations"):
        assert anon_client.get(f"{API}/resumes/{resume_a.pk}/{path}/").status_code in {401, 403}
    assert anon_client.post(
        f"{API}/resumes/{resume_a.pk}/analyze/", {}, format="json"
    ).status_code in {401, 403}


def test_analyses_endpoint_now_completes_instead_of_staying_queued(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    version = _version(resume_a, user_a)
    response = client_a.post(f"{API}/analyses/", {"resume_version": str(version.pk)}, format="json")
    assert response.status_code == 201
    assert _data(response)["status"] == "completed"
