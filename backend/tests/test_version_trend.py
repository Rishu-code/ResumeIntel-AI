"""Score trend across versions (FR-601): last 10 versions, oldest first, owner-only."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.analysis.models import ResumeAnalysis, ResumeScore
from apps.resumes.models import Resume, ResumeVersion

pytestmark = pytest.mark.django_db
API = "/api/v1"


def _version(resume: Resume, user: Any, number: int) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=number,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=f"Version {number} text.",
        created_by=user,
    )


def _scored(version: ResumeVersion, user: Any, overall: int, minutes: int = 0) -> ResumeAnalysis:
    analysis = ResumeAnalysis.objects.create(
        owner=user,
        resume_version=version,
        status=ResumeAnalysis.Status.COMPLETED,
        completed_at=timezone.now() + timedelta(minutes=minutes),
    )
    ResumeScore.objects.create(analysis=analysis, overall=overall, formula_version="v1")
    return analysis


def test_trend_returns_the_last_ten_versions_oldest_first(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    for number in range(1, 13):
        _version(resume_a, user_a, number)
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/trend/").json()["data"]
    numbers = [p["version_number"] for p in data["points"]]
    assert numbers == list(range(3, 13))
    assert data["limit"] == 10


def test_scores_come_from_the_latest_completed_analysis(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    v1 = _version(resume_a, user_a, 1)
    v2 = _version(resume_a, user_a, 2)
    _scored(v1, user_a, 60)
    _scored(v1, user_a, 70, minutes=1)  # later analysis of the same version wins
    ResumeAnalysis.objects.create(  # failed analysis is ignored
        owner=user_a, resume_version=v2, status=ResumeAnalysis.Status.FAILED
    )
    points = client_a.get(f"{API}/resumes/{resume_a.pk}/trend/").json()["data"]["points"]
    assert points[0]["version_number"] == 1
    assert points[0]["overall"] == 70
    assert points[1]["version_number"] == 2
    assert points[1]["overall"] is None
    assert points[1]["analysis_id"] is None


def test_unanalysed_versions_stay_in_the_trend_as_gaps(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a, 1)
    _scored(_version(resume_a, user_a, 2), user_a, 55)
    points = client_a.get(f"{API}/resumes/{resume_a.pk}/trend/").json()["data"]["points"]
    assert [p["overall"] for p in points] == [None, 55]


def test_trend_is_owner_only(client_b: APIClient, resume_a: Resume, user_a: Any) -> None:
    _version(resume_a, user_a, 1)
    assert client_b.get(f"{API}/resumes/{resume_a.pk}/trend/").status_code == 404


def test_trend_needs_sign_in(resume_a: Resume) -> None:
    assert APIClient().get(f"{API}/resumes/{resume_a.pk}/trend/").status_code in (401, 403)
