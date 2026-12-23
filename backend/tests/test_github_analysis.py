"""GitHub profile analyzer (Phase 19). The GitHub API is faked; nothing here reaches the network.

The feature flag stays off in production until legal sign-off. These tests turn it on only inside
their own settings override.
"""

from __future__ import annotations

import base64
import json
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.github_analysis import services
from apps.github_analysis.client import API_BASE, GitHubClient
from apps.github_analysis.models import GitHubAnalysis
from apps.github_analysis.services import create_github_analysis
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion
from apps.subscriptions.models import UsageRecord

pytestmark = pytest.mark.django_db
API = "/api/v1"
USER = "ada-dev"
RESUME = """Ada Lovelace
Skills: Python, Django, Docker, PostgreSQL
- Built a payments API in Python and Django for three services
"""
README = (
    """# Payments

A REST API for recording payments. It uses Django and Docker.

## Installation

Run `uv sync` to install the dependencies.

## Usage

Start the server with `uv run python manage.py runserver` and call the API.

## Features

Idempotent requests, webhooks and audit logs for every payment change in the system.
"""
    + " word" * 40
)


def b64(text: str) -> dict[str, str]:
    return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


class FakeGitHub:
    def __init__(self) -> None:
        self.routes: dict[str, tuple[int, Any, int | None]] = {}
        self.requests: list[tuple[str, dict[str, str]]] = []
        self.remaining = 4999

    def route(
        self, path: str, data: Any = None, *, status: int = 200, remaining: int | None = None
    ) -> None:
        self.routes[path] = (status, data, remaining)

    def transport(self, url: str, headers: dict[str, str]) -> tuple[int, dict[str, str], bytes]:
        path = url.removeprefix(API_BASE)
        self.requests.append((path, dict(headers)))
        if path not in self.routes:
            return 404, {}, b'{"message":"Not Found"}'
        status, data, remaining = self.routes[path]
        value = remaining if remaining is not None else self.remaining
        headers_out = {"x-ratelimit-remaining": str(value)}
        body = json.dumps(data).encode() if data is not None else b""
        return status, headers_out, body

    def client(self, token: str = "") -> GitHubClient:
        return GitHubClient(token, transport=self.transport)


def _repo(name: str, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "name": name,
        "owner": {"login": USER},
        "html_url": f"https://github.com/{USER}/{name}",
        "description": f"{name} project",
        "language": "Python",
        "topics": [],
        "homepage": "",
        "has_pages": False,
        "fork": False,
        "archived": False,
    }
    row.update(overrides)
    return row


@pytest.fixture
def github() -> FakeGitHub:
    fake = FakeGitHub()
    fake.route(f"/users/{USER}", {"login": USER, "type": "User"})
    fake.route(
        f"/users/{USER}/repos?type=owner&sort=pushed&per_page=30",
        [
            _repo("payments", topics=["django", "docker"]),
            _repo("forked-lib", fork=True),
            _repo("old-tool", archived=True),
            _repo("dashboard", language="TypeScript", description="React dashboard"),
        ],
    )
    fake.route(f"/repos/{USER}/payments/readme", b64(README))
    fake.route(f"/repos/{USER}/payments/languages", {"Python": 9000, "Dockerfile": 200})
    fake.route(
        f"/repos/{USER}/payments/contents/",
        [
            {"name": n}
            for n in [
                "src",
                "tests",
                "Dockerfile",
                "pyproject.toml",
                "README.md",
                ".gitignore",
                "LICENSE",
                "uv.lock",
            ]
        ],
    )
    fake.route(f"/repos/{USER}/payments/contents/.github/workflows", [{"name": "ci.yml"}])
    fake.route(
        f"/repos/{USER}/payments/contents/.github/workflows/ci.yml",
        b64("jobs:\n  test:\n    steps:\n      - run: uv run pytest\n"),
    )
    fake.route(f"/repos/{USER}/dashboard/readme", status=404)
    fake.route(f"/repos/{USER}/dashboard/languages", {"TypeScript": 5000})
    fake.route(f"/repos/{USER}/dashboard/contents/", [{"name": "package.json"}, {"name": "src"}])
    fake.route(f"/repos/{USER}/dashboard/contents/.github/workflows", status=404)
    return fake


@pytest.fixture
def resume(user_a: Any) -> ResumeVersion:
    owned = Resume.objects.create(owner=user_a, title="GitHub check resume")
    return ResumeVersion.objects.create(resume=owned, version_number=1, content_text=RESUME)


def _run(
    user: Any,
    github: FakeGitHub,
    *,
    resume_version: ResumeVersion | None = None,
    job: JobDescription | None = None,
    token: str = "",
) -> GitHubAnalysis:
    return create_github_analysis(
        owner=user,
        username=USER,
        resume_version=resume_version,
        job=job,
        client=github.client(token),
    )


# service: the report ------------------------------------------------------------------------


def test_only_original_public_repositories_are_analysed(user_a: Any, github: FakeGitHub) -> None:
    analysis = _run(user_a, github)
    report = analysis.report
    assert analysis.status == GitHubAnalysis.Status.COMPLETED
    assert report["repos_analysed"] == 2
    assert report["forks_skipped"] == 1
    assert {r["name"] for r in report["repositories"]} == {"payments", "dashboard"}
    assert not any("forked-lib" in path or "old-tool" in path for path, _ in github.requests)


def test_readme_sections_and_missing_readme_are_reported(user_a: Any, github: FakeGitHub) -> None:
    report = _run(user_a, github).report
    payments = next(r for r in report["repositories"] if r["name"] == "payments")
    dashboard = next(r for r in report["repositories"] if r["name"] == "dashboard")
    assert payments["readme"]["sections"]["installation"] is True
    assert payments["readme"]["sections"]["usage"] is True
    assert "testing" in payments["readme"]["missing_sections"]
    assert dashboard["readme"]["present"] is False
    assert any(
        item["repo"] == "dashboard" and item["priority"] == "high"
        for item in report["repository_recommendations"]
    )
    suggestion_text = " ".join(
        text for block in report["readme_suggestions"] for text in block["suggestions"]
    )
    assert "Testing section" in suggestion_text


def test_structure_testing_and_deployment_are_read_from_the_repository(
    user_a: Any, github: FakeGitHub
) -> None:
    payments = next(
        r for r in _run(user_a, github).report["repositories"] if r["name"] == "payments"
    )
    assert payments["structure"]["has_source_folder"] is True
    assert payments["structure"]["has_license_file"] is True
    assert payments["structure"]["has_lock_file"] is True
    assert payments["testing"]["has_test_folder"] is True
    assert payments["testing"]["ci_runs_tests"] is True
    assert payments["deployment"]["deploy_files"] == ["Dockerfile"]
    assert payments["deployment"]["live_link_checked"] is False


def test_a_repository_without_tests_gets_a_testing_recommendation(
    user_a: Any, github: FakeGitHub
) -> None:
    report = _run(user_a, github).report
    assert any(
        item["repo"] == "dashboard" and "tests" in item["action"]
        for item in report["repository_recommendations"]
    )


def test_consistency_names_confirmed_missing_and_unlisted_skills(
    user_a: Any, github: FakeGitHub, resume: ResumeVersion
) -> None:
    report = _run(user_a, github, resume_version=resume).report
    consistency = report["consistency"]
    assert "python" in consistency["confirmed"]
    assert "postgresql" in consistency["resume_not_visible"]
    assert "typescript" in [item["skill"] for item in consistency["repo_not_in_resume"]]


def test_resume_evidence_points_to_resume_lines_and_repositories(
    user_a: Any, github: FakeGitHub, resume: ResumeVersion
) -> None:
    evidence = _run(user_a, github, resume_version=resume).report["resume_evidence"]
    python_rows = [row for row in evidence if row["skill"] == "python"]
    assert python_rows
    assert python_rows[0]["resume_lines"] == [2, 3]
    assert python_rows[0]["url"].startswith("https://github.com/ada-dev/")


def test_a_job_sets_the_target_skills_that_are_not_visible(user_a: Any, github: FakeGitHub) -> None:
    job = JobDescription.objects.create(
        owner=user_a,
        title="Platform engineer",
        raw_text="Required: Python, Kubernetes.\nPreferred: Terraform.",
    )
    report = _run(user_a, github, job=job).report
    assert "kubernetes" in report["consistency"]["target_not_visible"]
    assert isinstance(report["portfolio_ideas"], list)


def test_the_report_uses_no_score_and_says_what_is_not_measured(
    user_a: Any, github: FakeGitHub
) -> None:
    analysis = _run(user_a, github)
    assert analysis.score is None
    assert "not used" in analysis.report["not_measured"]
    assert "public_repos" not in analysis.report
    assert "/commits" not in json.dumps(analysis.report)


# service: privacy, scope and limits -------------------------------------------------------


def test_only_public_listing_paths_are_requested(user_a: Any, github: FakeGitHub) -> None:
    _run(user_a, github)
    paths = [path for path, _ in github.requests]
    assert all("/user/repos" not in path and "/user/" not in path for path in paths)
    assert all("/commits" not in path for path in paths)


def test_no_authorization_header_is_sent_without_a_server_token(
    user_a: Any, github: FakeGitHub
) -> None:
    _run(user_a, github, token="")
    assert all("Authorization" not in headers for _, headers in github.requests)


def test_the_server_token_is_sent_only_as_a_read_only_bearer_header(
    user_a: Any, github: FakeGitHub
) -> None:
    _run(user_a, github, token="server-token")
    assert all(
        headers.get("Authorization") == "Bearer server-token" for _, headers in github.requests
    )


def test_the_call_budget_stays_small(user_a: Any, github: FakeGitHub) -> None:
    analysis = _run(user_a, github)
    assert analysis.report["api"]["calls"] <= 30


def test_a_user_that_does_not_exist_fails_cleanly(user_a: Any, github: FakeGitHub) -> None:
    github.routes.pop(f"/users/{USER}")
    analysis = _run(user_a, github)
    assert analysis.status == GitHubAnalysis.Status.FAILED
    assert analysis.failure_reason == "user_not_found"


def test_an_organization_account_is_refused(user_a: Any, github: FakeGitHub) -> None:
    github.route(f"/users/{USER}", {"login": USER, "type": "Organization"})
    analysis = _run(user_a, github)
    assert analysis.failure_reason == "not_a_user_account"


def test_a_low_rate_limit_stops_early_and_says_so(user_a: Any, github: FakeGitHub) -> None:
    github.remaining = 2
    analysis = _run(user_a, github)
    assert analysis.status == GitHubAnalysis.Status.COMPLETED
    assert analysis.report["repos_analysed"] == 0
    assert analysis.report["api"]["partial"] is True
    assert analysis.report["api"]["partial_reason"] == "rate_limit_low"


def test_a_rate_limit_hit_mid_run_keeps_the_repositories_already_read(
    user_a: Any, github: FakeGitHub
) -> None:
    github.route(f"/repos/{USER}/dashboard/readme", {"message": "limit"}, status=403, remaining=0)
    analysis = _run(user_a, github)
    assert analysis.report["repos_analysed"] == 1
    assert analysis.report["api"]["partial"] is True
    assert analysis.report["api"]["partial_reason"] == "rate_limited"


def test_usage_is_recorded_for_each_run(user_a: Any, github: FakeGitHub) -> None:
    _run(user_a, github)
    total = sum(
        row.count
        for row in UsageRecord.objects.filter(
            owner=user_a, feature=UsageRecord.Feature.GITHUB_ANALYSIS
        )
    )
    assert total == 1


# API --------------------------------------------------------------------------------------


@pytest.fixture
def api_github(github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, settings: Any) -> FakeGitHub:
    settings.FEATURE_GITHUB_ANALYSIS = True
    settings.GITHUB_API_TOKEN = "secret-server-token"
    monkeypatch.setattr(services, "GitHubClient", lambda token="": github.client(token))
    return github


def test_api_runs_the_analysis_and_returns_the_report(
    client_a: APIClient, api_github: FakeGitHub
) -> None:
    response = client_a.post(
        f"{API}/github-analyses/", {"username": USER, "consent": True}, format="json"
    )
    assert response.status_code == 201, response.content
    data = response.json()["data"]
    assert data["status"] == "completed"
    assert data["report"]["repos_analysed"] == 2
    assert "score" not in data


def test_api_never_returns_the_server_token(client_a: APIClient, api_github: FakeGitHub) -> None:
    response = client_a.post(
        f"{API}/github-analyses/", {"username": USER, "consent": True}, format="json"
    )
    assert "secret-server-token" not in response.content.decode()


@pytest.mark.parametrize("username", ["../../admin", "ada%2Fdev", "ada dev", "-leading", ""])
def test_api_refuses_usernames_that_could_change_the_request_path(
    client_a: APIClient, api_github: FakeGitHub, username: str
) -> None:
    response = client_a.post(
        f"{API}/github-analyses/", {"username": username, "consent": True}, format="json"
    )
    assert response.status_code == 400
    assert api_github.requests == []


def test_api_refuses_another_users_resume_version(
    client_a: APIClient, client_b: APIClient, api_github: FakeGitHub, user_b: Any
) -> None:
    other = Resume.objects.create(owner=user_b, title="Bob")
    foreign = ResumeVersion.objects.create(resume=other, version_number=1, content_text="x")
    response = client_a.post(
        f"{API}/github-analyses/",
        {"username": USER, "consent": True, "resume_version": str(foreign.pk)},
        format="json",
    )
    assert response.status_code == 400


def test_api_hides_other_users_analyses(
    client_a: APIClient, client_b: APIClient, api_github: FakeGitHub
) -> None:
    created = client_a.post(
        f"{API}/github-analyses/", {"username": USER, "consent": True}, format="json"
    )
    analysis_id = created.json()["data"]["id"]
    assert client_b.get(f"{API}/github-analyses/{analysis_id}/").status_code == 404
    assert analysis_id not in [
        row["id"] for row in client_b.get(f"{API}/github-analyses/").json()["data"]
    ]


def test_api_still_refuses_while_the_flag_is_off(client_a: APIClient, settings: Any) -> None:
    settings.FEATURE_GITHUB_ANALYSIS = False
    response = client_a.post(
        f"{API}/github-analyses/", {"username": USER, "consent": True}, format="json"
    )
    assert response.status_code == 403


def test_the_github_scope_has_its_own_rate_limit() -> None:
    from django.conf import settings as django_settings

    assert django_settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["github"] == "10/hour"
