"""Career intelligence (FR-602 improvement loop, FR-904 roadmaps and link checks)."""

from __future__ import annotations

from typing import Any

import pytest
from django.db import IntegrityError
from rest_framework.test import APIClient

from apps.career.improvement import PROGRESS_CYCLES, progress, record_cycle
from apps.career.link_checker import check_all, check_one, default_fetch
from apps.career.models import (
    CareerRoadmap,
    ImprovementCycle,
    ImprovementGoal,
    LearningResource,
    RoadmapMilestone,
)
from apps.career.roadmap import generate_steps
from apps.jobs.models import JobDescription, JobMatch
from apps.resumes.models import Resume, ResumeVersion
from apps.skills.models import Skill

pytestmark = pytest.mark.django_db
API = "/api/v1"

WEAK = "Jane Example\nExperience\n- Responsible for APIs\nSkills\nPython\n"
BETTER = (
    "Jane Example\nExperience\n- Built internal APIs serving 40 teams\n"
    "- Reduced billing latency by 30% in 2024\nSkills\nPython, Django\n"
)
BEST = BETTER + "- Led migration to PostgreSQL, cutting costs by 20% in 2025\nEducation\nBSc 2019\n"


# ---------- link checker (FR-904) ----------


def _resource(url: str = "https://example.com/course", **kwargs: Any) -> LearningResource:
    skill, _ = Skill.objects.get_or_create(
        name="Kubernetes", defaults={"slug": "kubernetes", "category": "tool"}
    )
    return LearningResource.objects.create(
        skill=skill, title="Kubernetes basics", provider="Example", url=url, **kwargs
    )


def test_a_successful_answer_verifies_the_link() -> None:
    resource = _resource()
    assert check_one(resource, lambda url: 200) == LearningResource.Status.VERIFIED
    resource.refresh_from_db()
    assert resource.http_status == 200
    assert resource.last_checked_at is not None


def test_a_redirect_counts_as_reachable_and_a_404_does_not() -> None:
    assert check_one(_resource(), lambda url: 301) == LearningResource.Status.VERIFIED
    other = _resource(url="https://example.com/gone")
    assert check_one(other, lambda url: 404) == LearningResource.Status.BROKEN


def test_a_network_error_leaves_the_link_unverified_not_broken() -> None:
    resource = _resource(status=LearningResource.Status.VERIFIED)

    def offline(url: str) -> int:
        raise OSError("timeout")

    assert check_one(resource, offline) == LearningResource.Status.UNVERIFIED


def test_plain_http_links_cannot_be_stored_or_fetched() -> None:
    skill = Skill.objects.create(name="Docker", slug="docker", category="tool")
    with pytest.raises(IntegrityError):
        LearningResource.objects.create(
            skill=skill, title="Old", provider="X", url="http://example.com/a"
        )
    with pytest.raises(ValueError):
        default_fetch("http://example.com/a")


def test_check_all_counts_each_outcome() -> None:
    _resource(url="https://example.com/a")
    _resource(url="https://example.com/b")
    _resource(url="https://example.com/c")
    statuses = iter([200, 404, OSError("down")])

    def fetch(url: str) -> int:
        value = next(statuses)
        if isinstance(value, Exception):
            raise value
        return value

    counts = check_all(fetch)
    assert counts["checked"] == 3
    assert counts[LearningResource.Status.VERIFIED] == 1
    assert counts[LearningResource.Status.BROKEN] == 1
    assert counts[LearningResource.Status.UNVERIFIED] == 1


# ---------- roadmap generation (FR-904) ----------


@pytest.fixture
def roadmap(user_a: Any) -> CareerRoadmap:
    return CareerRoadmap.objects.create(owner=user_a, title="Backend path", target_role="Backend")


@pytest.fixture
def match(user_a: Any, resume_a: Resume) -> JobMatch:
    version = ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=WEAK,
        created_by=user_a,
    )
    job = JobDescription.objects.create(
        owner=user_a, title="Backend engineer", raw_text="Python and Kubernetes required."
    )
    return JobMatch.objects.create(
        owner=user_a,
        job=job,
        resume_version=version,
        score=40,
        result={
            "missing_required_skills": ["Kubernetes", "Terraform"],
            "missing_preferred_skills": ["kubernetes", "Go"],
        },
    )


def test_roadmap_steps_follow_required_gaps_then_preferred_without_duplicates(
    roadmap: CareerRoadmap, match: JobMatch
) -> None:
    result = generate_steps(roadmap, match.result)
    assert result == {"created": 3, "skipped": 0}
    titles = list(roadmap.milestones.values_list("title", flat=True))
    assert titles == [
        "Close the gap: Kubernetes",
        "Close the gap: Terraform",
        "Close the gap: Go",
    ]


def test_only_a_verified_resource_is_attached_to_a_step(
    roadmap: CareerRoadmap, match: JobMatch
) -> None:
    _resource(status=LearningResource.Status.UNVERIFIED)  # Kubernetes, not verified
    generate_steps(roadmap, match.result)
    kubernetes = roadmap.milestones.get(title="Close the gap: Kubernetes")
    assert kubernetes.resource is None
    assert "No verified learning resource yet" in kubernetes.description
    assert "only if you have real experience" in kubernetes.description


def test_a_verified_resource_is_named_in_the_step(roadmap: CareerRoadmap, match: JobMatch) -> None:
    resource = _resource(status=LearningResource.Status.VERIFIED)
    generate_steps(roadmap, match.result)
    step = roadmap.milestones.get(title="Close the gap: Kubernetes")
    assert step.resource == resource
    assert "Kubernetes basics (Example)" in step.description


def test_generating_again_adds_nothing_new(roadmap: CareerRoadmap, match: JobMatch) -> None:
    generate_steps(roadmap, match.result)
    assert generate_steps(roadmap, match.result) == {"created": 0, "skipped": 3}
    assert RoadmapMilestone.objects.filter(roadmap=roadmap).count() == 3


def test_api_generates_steps_for_an_owned_match(
    client_a: APIClient, roadmap: CareerRoadmap, match: JobMatch
) -> None:
    response = client_a.post(
        f"{API}/career/roadmaps/{roadmap.pk}/generate/", {"job_match": str(match.pk)}, format="json"
    )
    assert response.status_code == 200
    assert response.json()["data"]["created"] == 3


def client_b_owner() -> Any:
    from apps.accounts.models import User

    return User.objects.get(email="bob@example.test")


def test_api_refuses_another_users_match_and_roadmap(
    client_b: APIClient, roadmap: CareerRoadmap, match: JobMatch
) -> None:
    response = client_b.post(
        f"{API}/career/roadmaps/{roadmap.pk}/generate/", {"job_match": str(match.pk)}, format="json"
    )
    assert response.status_code == 404  # user A's roadmap is not visible to user B

    other = CareerRoadmap.objects.create(
        owner=client_b_owner(), title="Theirs", target_role="Backend"
    )
    client_b_match = client_b.post(
        f"{API}/career/roadmaps/{other.pk}/generate/", {"job_match": str(match.pk)}, format="json"
    )
    # User B owns this roadmap but not the match: refused as an invalid id, nothing is created.
    assert client_b_match.status_code == 400
    assert RoadmapMilestone.objects.count() == 0


# ---------- improvement loop (FR-602) ----------


def _version(resume: Resume, number: int, text: str, user: Any) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=number,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=text,
        created_by=user,
    )


@pytest.fixture
def goal(user_a: Any, resume_a: Resume) -> ImprovementGoal:
    return ImprovementGoal.objects.create(owner=user_a, resume=resume_a, target_score=None)


def test_progress_is_not_summarised_before_three_cycles(
    goal: ImprovementGoal, resume_a: Resume, user_a: Any
) -> None:
    record_cycle(goal, _version(resume_a, 1, WEAK, user_a))
    record_cycle(goal, _version(resume_a, 2, BETTER, user_a))
    body = progress(goal)
    assert body["status"] == "in_progress"
    assert body["cycles_recorded"] == 2
    assert body["cycles_needed"] == PROGRESS_CYCLES
    assert body["summary"] is None


def test_three_cycles_give_per_category_changes_and_linked_versions(
    goal: ImprovementGoal, resume_a: Resume, user_a: Any
) -> None:
    versions = [
        _version(resume_a, 1, WEAK, user_a),
        _version(resume_a, 2, BETTER, user_a),
        _version(resume_a, 3, BEST, user_a),
    ]
    for version in versions:
        record_cycle(goal, version)
    body = progress(goal)
    assert body["status"] == "in_progress"
    summary = body["summary"]
    assert summary["compared_versions"] == [str(versions[0].pk), str(versions[2].pk)]
    assert summary["overall_change"] == summary["overall_after"] - summary["overall_before"]
    assert {c["category"] for c in summary["categories"]}
    latest = ImprovementCycle.objects.filter(goal=goal).order_by("-position").first()
    assert latest is not None
    weakest = min(
        ((name, s) for name, s in latest.category_scores.items() if s is not None),
        key=lambda item: item[1],
    )
    assert summary["next_action"] == (
        f"Improve {weakest[0]} next. It is your lowest category at {weakest[1]}."
    )


def test_reaching_the_target_is_reported(
    goal: ImprovementGoal, resume_a: Resume, user_a: Any
) -> None:
    goal.target_score = 1
    goal.save(update_fields=["target_score"])
    for number, text in enumerate([WEAK, BETTER, BEST], start=1):
        record_cycle(goal, _version(resume_a, number, text, user_a))
    body = progress(goal)
    assert body["status"] == "target_reached"
    assert body["summary"]["next_action"].startswith("Target reached")


def test_a_cycle_needs_a_newer_version_of_the_same_resume(
    goal: ImprovementGoal, resume_a: Resume, user_a: Any
) -> None:
    latest = _version(resume_a, 2, BETTER, user_a)
    record_cycle(goal, latest)
    older = _version(resume_a, 1, WEAK, user_a)
    with pytest.raises(Exception) as excinfo:
        record_cycle(goal, older)
    assert getattr(excinfo.value, "error_code", "") == "version_not_newer"


def test_a_version_of_another_resume_is_refused(goal: ImprovementGoal, user_a: Any) -> None:
    other = Resume.objects.create(owner=user_a, title="Other")
    foreign = _version(other, 1, BETTER, user_a)
    with pytest.raises(Exception) as excinfo:
        record_cycle(goal, foreign)
    assert getattr(excinfo.value, "error_code", "") == "version_not_for_goal"


def test_goal_api_records_cycles_and_reports_progress(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    created = client_a.post(
        f"{API}/career/goals/",
        {"resume": str(resume_a.pk), "target_role": "Backend"},
        format="json",
    )
    assert created.status_code == 201
    goal_id = created.json()["data"]["id"]
    for number, text in enumerate([WEAK, BETTER], start=1):
        version = _version(resume_a, number, text, user_a)
        response = client_a.post(
            f"{API}/career/goals/{goal_id}/cycles/",
            {"resume_version": str(version.pk)},
            format="json",
        )
        assert response.status_code == 201
    progress_body = client_a.get(f"{API}/career/goals/{goal_id}/progress/").json()["data"]
    assert progress_body["status"] == "in_progress"
    assert progress_body["cycles_recorded"] == 2


def test_goal_api_refuses_another_users_resume_and_goal(
    client_b: APIClient, resume_a: Resume, goal: ImprovementGoal
) -> None:
    response = client_b.post(f"{API}/career/goals/", {"resume": str(resume_a.pk)}, format="json")
    assert response.status_code == 400
    assert client_b.get(f"{API}/career/goals/{goal.pk}/progress/").status_code == 404


def test_anonymous_requests_are_rejected(anon_client: APIClient, goal: ImprovementGoal) -> None:
    assert anon_client.get(f"{API}/career/goals/{goal.pk}/progress/").status_code in (401, 403)


def test_the_weekly_link_command_reports_counts() -> None:
    from io import StringIO

    from django.core.management import call_command

    out = StringIO()
    call_command("check_learning_links", stdout=out)
    assert out.getvalue().strip().startswith("checked=0 verified=0 broken=0 unverified=0")


# ---------- milestone create without a position (browser check regression) ----------


def test_a_milestone_without_a_position_gets_the_next_one(client_a: APIClient, user_a: Any) -> None:
    roadmap = CareerRoadmap.objects.create(owner=user_a, title="Plan", target_role="Engineer")
    for title in ("First step", "Second step"):
        response = client_a.post(
            f"{API}/career/milestones/",
            {"roadmap": str(roadmap.pk), "title": title},
            format="json",
        )
        assert response.status_code == 201, response.content
    positions = list(roadmap.milestones.order_by("position").values_list("position", flat=True))
    assert positions == [1, 2]


def test_a_repeated_explicit_position_is_refused(client_a: APIClient, user_a: Any) -> None:
    roadmap = CareerRoadmap.objects.create(owner=user_a, title="Plan", target_role="Engineer")
    body = {"roadmap": str(roadmap.pk), "title": "Taken", "position": 1}
    assert client_a.post(f"{API}/career/milestones/", body, format="json").status_code == 201
    again = client_a.post(f"{API}/career/milestones/", {**body, "title": "Clash"}, format="json")
    assert again.status_code == 400
    assert roadmap.milestones.count() == 1
