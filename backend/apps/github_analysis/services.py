"""GitHub profile analysis (Phase 19). Gated by settings.FEATURE_GITHUB_ANALYSIS.

The flag stays off until legal sign-off on the consent text (TASKS.md, R-12). The analysis runs
inside the request under a small fixed budget of read-only calls.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.career.project_engine import recommend_projects
from apps.github_analysis import rules
from apps.github_analysis.client import GitHubClient, GitHubError, repo_path, user_path
from apps.github_analysis.models import GitHubAnalysis
from apps.jobs.matching.job_profile import extract_profile
from apps.jobs.matching.taxonomy import normalise_skill
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record

MAX_REPOS = 5
MAX_WORKFLOWS = 2
REMAINING_FLOOR = 5
DISCLAIMER = (
    "Checks are rule-based and describe what is visible in public repositories. They are not a "
    "measure of developer ability, and no score is given."
)
LIMITS = (
    "Public repositories only: the analyzer never asks for private repositories and never uses a "
    "user's own token. It reads the README, the languages, the top-level file list and up to two "
    f"CI workflows for each of up to {MAX_REPOS} recently updated repositories. Forks and archived "
    "repositories are skipped. Deployment links are listed but not opened. Without a server token "
    "GitHub limits unauthenticated requests per address, so a run can stop early."
)
NOT_MEASURED = "Repository count and commit frequency are not used. Neither shows ability reliably."


def _workflow_names(listing: Any) -> list[str]:
    if not isinstance(listing, list):
        return []
    names = [
        item["name"]
        for item in listing
        if isinstance(item, dict) and str(item.get("name", "")).endswith((".yml", ".yaml"))
    ]
    return names[:MAX_WORKFLOWS]


def _analyse_repo(client: GitHubClient, repo: dict[str, Any]) -> dict[str, Any]:
    owner = repo["owner"]["login"]
    name = repo["name"]
    base = repo_path(owner, name)
    readme_text = rules.decode_content(client.get(f"{base}/readme").data)
    languages = client.get(f"{base}/languages").data or {}
    root_listing = client.get(f"{base}/contents/").data or []
    root = {item["name"] for item in root_listing if isinstance(item, dict) and "name" in item}
    workflow_listing = client.get(f"{base}/contents/.github/workflows")
    workflow_names = _workflow_names(workflow_listing.data)
    workflow_texts = [
        rules.decode_content(
            client.get(f"{base}/contents/.github/workflows/{quote(file, safe='')}").data
        )
        for file in workflow_names
    ]
    readme = rules.readme_check(readme_text)
    structure = rules.structure_check(root, set(workflow_names))
    testing = rules.testing_check(root, workflow_texts)
    description = repo.get("description") or ""
    deployment = rules.deployment_check(
        root, workflow_texts, repo.get("homepage") or "", bool(repo.get("has_pages"))
    )
    return {
        "name": name,
        "url": repo["html_url"],
        "description": description,
        "language": repo.get("language") or "",
        "readme": readme,
        "structure": structure,
        "testing": testing,
        "deployment": deployment,
        "skills": rules.repo_skills(repo, languages, readme_text),
        "recommendations": rules.repo_recommendations(
            repo_name=name,
            description=description,
            readme=readme,
            structure=structure,
            testing=testing,
            deployment=deployment,
        ),
        "readme_suggestions": rules.readme_suggestions(readme, name),
    }


def _target_skills(job: Any | None, resume_text: str) -> list[str]:
    if job is None:
        return []
    profile = extract_profile(job.title or "", job.raw_text or "")
    skills: list[str] = []
    for item in [*profile.required_skills, *profile.preferred_skills]:
        skill = normalise_skill(item.text)
        if skill and skill not in skills:
            skills.append(skill)
    return skills


def _run(
    client: GitHubClient,
    username: str,
    *,
    resume_text: str,
    job: Any | None,
) -> dict[str, Any]:
    profile = client.get(user_path(username))
    if profile.status == 404 or profile.data is None:
        raise GitHubError("user_not_found", "No GitHub user has that name.")
    if profile.data.get("type") != "User":
        raise GitHubError("not_a_user_account", "Enter a personal account, not an organization.")

    listing = client.get(
        f"/users/{quote(username, safe='')}/repos?type=owner&sort=pushed&per_page=30"
    )
    rows = [row for row in (listing.data or []) if isinstance(row, dict)]
    forks = sum(1 for row in rows if row.get("fork"))
    candidates = [row for row in rows if not row.get("fork") and not row.get("archived")]
    selected = candidates[:MAX_REPOS]

    repos: list[dict[str, Any]] = []
    partial_reason = ""
    for row in selected:
        if client.remaining is not None and client.remaining < REMAINING_FLOOR:
            partial_reason = "rate_limit_low"
            break
        try:
            repos.append(_analyse_repo(client, row))
        except GitHubError as exc:
            partial_reason = exc.reason
            break

    not_analysed = len(candidates) - len(repos)
    consistency = rules.consistency(resume_text, _target_skills(job, resume_text), repos)
    have = set(consistency["confirmed"])
    missing = set(consistency["target_not_visible"])
    repo_items = sorted(
        (item for repo in repos for item in repo["recommendations"]),
        key=lambda item: rules.PRIORITY_ORDER[item["priority"]],
    )
    return {
        "username": username,
        "disclaimer": DISCLAIMER,
        "limits": LIMITS,
        "not_measured": NOT_MEASURED,
        "api": {
            "calls": client.calls,
            "rate_limit_remaining": client.remaining,
            "partial": bool(partial_reason) or not_analysed > 0,
            "partial_reason": partial_reason,
        },
        "repos_listed": len(rows),
        "forks_skipped": forks,
        "repos_analysed": len(repos),
        "repos_not_analysed": not_analysed,
        "repositories": [
            {
                key: repo[key]
                for key in (
                    "name",
                    "url",
                    "language",
                    "description",
                    "readme",
                    "structure",
                    "testing",
                    "deployment",
                )
            }
            for repo in repos
        ],
        "profile_improvements": rules.profile_items(len(repos), forks, consistency, not_analysed),
        "repository_recommendations": repo_items,
        "readme_suggestions": [
            {"repo": repo["name"], "suggestions": repo["readme_suggestions"]} for repo in repos
        ],
        "portfolio_ideas": recommend_projects(missing, have),
        "consistency": {
            key: consistency[key]
            for key in (
                "confirmed",
                "resume_not_visible",
                "repo_not_in_resume",
                "target_not_visible",
            )
        },
        "resume_evidence": consistency["evidence"],
    }


@transaction.atomic
def create_github_analysis(
    *,
    owner: Any,
    username: str,
    resume_version: Any | None = None,
    job: Any | None = None,
    client: GitHubClient | None = None,
) -> GitHubAnalysis:
    """Records consent, runs the analysis and stores the report. Needs the feature flag on."""
    analysis = GitHubAnalysis.objects.create(
        owner=owner,
        username=username,
        consent_given_at=timezone.now(),
        consent_version=settings.GITHUB_CONSENT_VERSION,
        resume_version=resume_version,
        job=job,
    )
    record_usage(owner, UsageRecord.Feature.GITHUB_ANALYSIS)
    resume_text = (resume_version.content_text or "") if resume_version is not None else ""
    active = client or GitHubClient(getattr(settings, "GITHUB_API_TOKEN", ""))
    try:
        report = _run(active, username, resume_text=resume_text, job=job)
    except GitHubError as exc:
        analysis.status = GitHubAnalysis.Status.FAILED
        analysis.failure_reason = exc.reason
        analysis.report = {"limits": LIMITS, "message": exc.message}
    else:
        analysis.status = GitHubAnalysis.Status.COMPLETED
        analysis.findings = report["profile_improvements"]
        analysis.report = report
    analysis.save()
    record(
        "github_analysis.completed",
        actor=owner,
        obj=analysis,
        metadata={"status": analysis.status, "reason": analysis.failure_reason},
    )
    return analysis
