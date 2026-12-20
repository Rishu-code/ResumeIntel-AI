"""Report generation, owner-only downloads, dashboard figures and cross-user isolation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.analysis.report_services import create_report
from apps.analysis.reports import SECTION_TITLES, render_pdf, report_sections
from apps.analysis.services import run_analysis
from apps.resumes.models import Resume, ResumeVersion
from tests.test_scoring_rules import STRONG

API = "/api/v1"


def _data(response: Any) -> Any:
    return response.json()["data"]


@pytest.fixture
def report_root(tmp_path: Path, settings: Any) -> Path:
    settings.RESUME_REPORT_ROOT = str(tmp_path / "reports")
    return tmp_path / "reports"


def _analysed(resume: Resume, owner: Any, text: str = STRONG, title: str | None = None) -> Any:
    if title:
        resume.title = title
        resume.save(update_fields=["title"])
    version = ResumeVersion.objects.create(
        resume=resume,
        version_number=ResumeVersion.objects.filter(resume=resume).count() + 1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=text,
        created_by=owner,
    )
    return run_analysis(owner=owner, resume_version=version, target_job=None)


def test_report_sections_cover_all_ten_parts(resume_a: Resume, user_a: Any) -> None:
    analysis = _analysed(resume_a, user_a)
    data = report_sections(analysis)
    assert data["section_titles"] == SECTION_TITLES
    assert len(SECTION_TITLES) == 10
    assert data["overall"] == analysis.score.overall
    assert data["mode"] == "General"
    assert "estimates" in data["disclaimer"]
    assert data["methodology"]["llm_used"] is False
    assert all(i["severity"] != "passed" for i in data["issues"])


def test_render_pdf_produces_a_pdf_and_escapes_markup(resume_a: Resume, user_a: Any) -> None:
    analysis = _analysed(resume_a, user_a, title="<b>Odd</b> & title")
    pdf = render_pdf(report_sections(analysis))
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 2000


def test_create_report_stores_file_privately_and_removes_it_on_delete(
    resume_a: Resume, user_a: Any, report_root: Path
) -> None:
    analysis = _analysed(resume_a, user_a)
    report = create_report(owner=user_a, analysis=analysis)
    stored = report_root / report.file.name
    assert stored.exists()
    assert report.size_bytes == stored.stat().st_size
    assert len(report.sha256) == 64
    report.delete()
    assert not stored.exists()


def test_generate_list_and_download_report(
    client_a: APIClient, resume_a: Resume, user_a: Any, report_root: Path
) -> None:
    _analysed(resume_a, user_a)
    created = client_a.post(f"{API}/resumes/{resume_a.pk}/reports/", {}, format="json")
    assert created.status_code == 201
    report = _data(created)
    listed = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/reports/"))
    assert [r["id"] for r in listed] == [report["id"]]
    download = client_a.get(report["download_url"])
    assert download.status_code == 200
    assert download["Content-Type"] == "application/pdf"
    assert "attachment" in download["Content-Disposition"]
    assert download["Cache-Control"] == "private, no-store"
    assert b"".join(download.streaming_content).startswith(b"%PDF")


def test_report_requires_a_completed_analysis(client_a: APIClient, resume_a: Resume) -> None:
    response = client_a.post(f"{API}/resumes/{resume_a.pk}/reports/", {}, format="json")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "analysis_not_found"


def test_other_users_cannot_generate_list_or_download(
    client_a: APIClient, client_b: APIClient, resume_a: Resume, user_a: Any, report_root: Path
) -> None:
    _analysed(resume_a, user_a)
    report = _data(client_a.post(f"{API}/resumes/{resume_a.pk}/reports/", {}, format="json"))
    assert (
        client_b.post(f"{API}/resumes/{resume_a.pk}/reports/", {}, format="json").status_code == 404
    )
    assert client_b.get(f"{API}/resumes/{resume_a.pk}/reports/").status_code == 404
    assert client_b.get(report["download_url"]).status_code == 404


def test_anonymous_download_is_refused(
    anon_client: APIClient, resume_a: Resume, user_a: Any, report_root: Path
) -> None:
    _analysed(resume_a, user_a)
    report = create_report(owner=user_a, analysis=_analysed(resume_a, user_a))
    assert anon_client.get(f"/api/v1/reports/{report.pk}/download/").status_code in {401, 403}


def test_dashboard_overview_uses_real_rows_and_is_empty_for_new_users(
    client_a: APIClient, user_a: Any
) -> None:
    empty = _data(client_a.get(f"{API}/dashboard/overview/"))
    assert empty["resume_count"] == 0
    assert empty["average_overall"] is None
    assert empty["resumes"] == []

    resume = Resume.objects.create(owner=user_a, title="Alice CV")
    analysis = _analysed(resume, user_a)
    data = _data(client_a.get(f"{API}/dashboard/overview/"))
    assert data["resume_count"] == 1
    assert data["analysis_count"] == 1
    assert data["scored_resume_count"] == 1
    assert data["average_overall"] == analysis.score.overall
    assert data["resumes"][0]["title"] == "Alice CV"
    assert data["recent_analyses"][0]["analysis_id"] == str(analysis.pk)


def test_overview_uses_latest_analysis_per_resume(client_a: APIClient, user_a: Any) -> None:
    resume = Resume.objects.create(owner=user_a, title="Versioned")
    _analysed(resume, user_a, text="EXPERIENCE\n- Helpful person\n- Thing happened here")
    latest = _analysed(resume, user_a)
    data = _data(client_a.get(f"{API}/dashboard/overview/"))
    assert data["scored_resume_count"] == 1
    assert data["average_overall"] == latest.score.overall
    assert data["analysis_count"] == 2


def test_dashboard_analytics_history_activity_and_distribution(
    client_a: APIClient, user_a: Any
) -> None:
    resume = Resume.objects.create(owner=user_a, title="Trend CV")
    first = _analysed(resume, user_a, text="EXPERIENCE\n- Helpful person\n- Thing happened here")
    second = _analysed(resume, user_a)
    data = _data(client_a.get(f"{API}/dashboard/analytics/"))
    assert [h["analysis_id"] for h in data["score_history"]] == [str(first.pk), str(second.pk)]
    assert sum(day["analyses"] for day in data["activity_by_day"]) == 2
    assert len(data["activity_by_day"]) == 30
    assert set(data["category_averages"]) <= {
        "ats_compatibility",
        "skills",
        "experience",
        "keywords",
        "achievements",
        "formatting",
        "grammar",
        "completeness",
    }
    assert set(data["severity_distribution"]) == {"critical", "high", "medium", "low"}


def test_dashboard_is_isolated_between_users(
    client_a: APIClient, client_b: APIClient, user_a: Any, user_b: Any
) -> None:
    resume = Resume.objects.create(owner=user_a, title="Private CV")
    _analysed(resume, user_a, title="Private CV")
    other = _data(client_b.get(f"{API}/dashboard/overview/"))
    assert other["resume_count"] == 0
    assert other["recent_analyses"] == []
    assert _data(client_b.get(f"{API}/dashboard/analytics/"))["score_history"] == []


def test_dashboard_requires_authentication(anon_client: APIClient) -> None:
    assert anon_client.get(f"{API}/dashboard/overview/").status_code in {401, 403}
    assert anon_client.get(f"{API}/dashboard/analytics/").status_code in {401, 403}
