"""Learning plan (Phase 17): skill graph, gap analysis, 30/60/90/180-day plans, projects, API.

The plan uses fixed rules and estimates. These tests check the rules, not real study times.
"""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.career import learning_graph as graph
from apps.career.learning_plan import PlanConfig, build_plan, estimated_hours
from apps.career.models import CareerRoadmap, LearningResource, RoadmapMilestone
from apps.career.project_engine import PROJECT_TEMPLATES, recommend_projects
from apps.jobs.matching.taxonomy import SKILL_ALIASES
from apps.jobs.models import JobDescription, JobMatch
from apps.notifications.models import Notification
from apps.resumes.models import Resume, ResumeVersion
from apps.skills.models import Skill

pytestmark = pytest.mark.django_db
API = "/api/v1"


def _result(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "matched_skills": ["python"],
        "missing_required_skills": ["django rest framework", "docker"],
        "missing_preferred_skills": ["scikit-learn"],
        "transferable_skills": [{"skill": "postgresql", "via": ["sql"]}],
        "evidence_matrix": [
            {"requirement": "python", "status": "met"},
            {"requirement": "docker", "status": "missing"},
            {"requirement": "kubernetes", "status": "uncertain"},
        ],
    }
    base.update(overrides)
    return base


# --- Graph -----------------------------------------------------------------------------------


def test_every_prerequisite_name_is_a_known_skill() -> None:
    for skill, pres in graph.PREREQUISITES.items():
        assert skill in SKILL_ALIASES, skill
        for pre in pres:
            assert pre in SKILL_ALIASES, (skill, pre)


def test_prerequisites_are_listed_before_the_skill_that_needs_them() -> None:
    order = [item["skill"] for item in graph.learning_order({"docker": 3}, set())]
    assert order.index("linux") < order.index("docker")


def test_a_cycle_in_the_prerequisites_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(graph.PREREQUISITES, "python", ("django",))
    with pytest.raises(graph.GraphError):
        graph.learning_order({"django": 3}, set())


def test_skills_the_user_already_has_are_not_relearned() -> None:
    order = [item["skill"] for item in graph.learning_order({"docker": 3}, {"linux"})]
    assert "linux" not in order


def test_higher_priority_comes_first_when_there_is_no_dependency() -> None:
    order = graph.learning_order({"rust": 1, "go": 3}, set())
    assert [item["skill"] for item in order] == ["go", "rust"]


def test_analysis_splits_the_gaps_into_the_spec_categories() -> None:
    analysis = graph.analyse(_result(), existing_skills=[])
    assert analysis["missing_mandatory_skills"] == ["django rest framework", "docker"]
    assert analysis["missing_preferred_skills"] == ["scikit-learn"]
    assert analysis["transferable_skills"] == ["postgresql"]
    assert analysis["skills_requiring_improvement"] == ["kubernetes"]
    assert "python" in analysis["existing_skills"]
    # Prerequisites of gaps that the user does not have are supporting skills.
    assert "django" in analysis["supporting_skills"]
    assert "linux" in analysis["supporting_skills"]


def test_radar_levels_come_from_the_evidence_status() -> None:
    points = {p["skill"]: p["level"] for p in graph.radar(_result(), existing_skills=["git"])}
    assert points["python"] == 1.0
    assert points["docker"] == 0.0
    assert points["kubernetes"] == 0.25
    assert points["git"] == 1.0


# --- Plan ------------------------------------------------------------------------------------


@pytest.mark.parametrize(("days", "weeks"), [(30, 5), (60, 9), (90, 13), (180, 26)])
def test_each_duration_gives_the_expected_number_of_weeks(days: int, weeks: int) -> None:
    assert PlanConfig(days, 5, "junior", "reading").weeks == weeks


def test_invalid_settings_are_refused() -> None:
    with pytest.raises(ValueError):
        PlanConfig(45, 5, "junior", "reading")
    with pytest.raises(ValueError):
        PlanConfig(30, 0, "junior", "reading")
    with pytest.raises(ValueError):
        PlanConfig(30, 41, "junior", "reading")
    with pytest.raises(ValueError):
        PlanConfig(30, 5, "wizard", "reading")
    with pytest.raises(ValueError):
        PlanConfig(30, 5, "junior", "telepathy")


def test_weekly_hours_never_exceed_the_budget() -> None:
    order = graph.learning_order({"docker": 3, "scikit-learn": 1}, set())
    plan = build_plan(order, set(), PlanConfig(60, 4, "junior", "reading"), lambda s: [], [])
    assert len(plan["weeks"]) == 9
    assert all(week["estimated_hours"] <= 4 for week in plan["weeks"])


def test_work_that_does_not_fit_is_listed_as_beyond_the_plan() -> None:
    order = graph.learning_order({"docker": 3, "scikit-learn": 1}, set())
    plan = build_plan(order, set(), PlanConfig(30, 2, "student", "reading"), lambda s: [], [])
    assert plan["beyond_plan"], "a 2-hour week cannot fit everything in 30 days"
    assert all(item["estimated_hours_left"] > 0 for item in plan["beyond_plan"])


def test_every_prerequisite_is_already_held_or_learned_in_an_earlier_item() -> None:
    order = graph.learning_order({"django rest framework": 3, "scikit-learn": 1}, set())
    plan = build_plan(order, set(), PlanConfig(180, 6, "mid", "hands_on"), lambda s: [], [])
    seen: set[str] = set()
    for week in plan["weeks"]:
        for item in week["learning_items"]:
            for pre in item["prerequisites"]:
                assert pre["skill"] in seen or pre["status"] == "already_have"
            seen.add(item["skill"])


def test_hours_are_estimates_and_the_plan_says_so() -> None:
    assert estimated_hours(3, "junior") == 12
    assert estimated_hours(3, "senior") == 7
    order = graph.learning_order({"docker": 3}, set())
    plan = build_plan(order, set(), PlanConfig(30, 5, "junior", "reading"), lambda s: [], [])
    assert "estimates" in plan["estimate_note"]


def test_resources_are_only_the_ones_passed_in_as_verified() -> None:
    order = graph.learning_order({"docker": 3}, set())
    plan = build_plan(
        order,
        set(),
        PlanConfig(30, 40, "junior", "reading"),
        lambda s: ["Verified guide (Example Press)"] if s == "docker" else [],
        [],
    )
    items = {i["skill"]: i for w in plan["weeks"] for i in w["learning_items"]}
    assert items["docker"]["learning_resources"] == ["Verified guide (Example Press)"]
    assert items["linux"]["learning_resources"] == []
    assert items["linux"]["resources_note"] == "No verified learning resource yet."


# --- Projects --------------------------------------------------------------------------------


def test_every_project_template_uses_known_skills_and_has_no_links() -> None:
    for template in PROJECT_TEMPLATES:
        for skill in template["required_skills"]:
            assert skill in SKILL_ALIASES, (template["id"], skill)
        assert "http" not in str(template)


def test_projects_are_chosen_by_the_missing_skills() -> None:
    projects = recommend_projects({"docker", "django rest framework"}, {"python"}, limit=3)
    assert projects[0]["id"] == "job-tracker-api"
    assert set(projects[0]["covers_missing_skills"]) == {"docker", "django rest framework"}
    assert all(p["covers_missing_skills"] for p in projects)


def test_no_project_is_suggested_when_no_skill_is_missing() -> None:
    assert recommend_projects(set(), {"python"}) == []


# --- API -------------------------------------------------------------------------------------


@pytest.fixture
def match_a(user_a: Any, resume_a: Resume, version_a: ResumeVersion) -> JobMatch:
    job = JobDescription.objects.create(owner=user_a, title="Backend engineer", raw_text="x")
    return JobMatch.objects.create(
        owner=user_a,
        job=job,
        resume_version=version_a,
        status=JobMatch.Status.COMPLETED,
        score=40,
        result=_result(),
    )


def _body(match: JobMatch, **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "job_match": str(match.pk),
        "duration_days": 30,
        "study_hours_per_week": 5,
        "experience_level": "junior",
        "learning_style": "hands_on",
        "existing_skills": ["git"],
        "target_role": "Backend engineer",
    }
    body.update(overrides)
    return body


def test_plan_api_returns_every_section(client_a: APIClient, match_a: JobMatch) -> None:
    response = client_a.post(f"{API}/career/learning-plans/", _body(match_a), format="json")
    assert response.status_code == 200, response.content
    data = response.json()["data"]
    assert set(data) >= {
        "analysis",
        "radar",
        "dependency_graph",
        "plan",
        "projects",
        "disclaimer",
    }
    assert data["plan"]["weeks"][0]["learning_items"]
    assert data["projects"], "missing skills should give project suggestions"


def test_plan_api_refuses_another_users_match(client_b: APIClient, match_a: JobMatch) -> None:
    response = client_b.post(f"{API}/career/learning-plans/", _body(match_a), format="json")
    assert response.status_code == 404


@pytest.mark.parametrize(
    "override",
    [{"duration_days": 45}, {"study_hours_per_week": 0}, {"learning_style": "telepathy"}],
)
def test_plan_api_refuses_bad_settings(
    client_a: APIClient, match_a: JobMatch, override: dict[str, Any]
) -> None:
    response = client_a.post(
        f"{API}/career/learning-plans/", _body(match_a, **override), format="json"
    )
    assert response.status_code == 400


def test_plan_api_needs_sign_in(match_a: JobMatch) -> None:
    response = APIClient().post(f"{API}/career/learning-plans/", _body(match_a), format="json")
    assert response.status_code in (401, 403)


def test_a_verified_resource_reaches_the_plan(client_a: APIClient, match_a: JobMatch) -> None:
    skill = Skill.objects.create(name="docker", slug="docker", category="tool")
    LearningResource.objects.create(
        skill=skill,
        title="Verified container guide",
        provider="Example Press",
        url="https://example.com/containers",
        status=LearningResource.Status.VERIFIED,
    )
    LearningResource.objects.create(
        skill=skill,
        title="Unverified note",
        provider="Nobody",
        url="https://example.com/unverified",
        status=LearningResource.Status.UNVERIFIED,
    )
    data = client_a.post(
        f"{API}/career/learning-plans/", _body(match_a, duration_days=90), format="json"
    ).json()["data"]
    found = [
        i
        for week in data["plan"]["weeks"]
        for i in week["learning_items"]
        if i["skill"] == "docker"
    ]
    assert found and found[0]["learning_resources"] == ["Verified container guide (Example Press)"]


# --- Milestone notifications -----------------------------------------------------------------


def test_marking_a_milestone_done_notifies_the_owner(client_a: APIClient, user_a: Any) -> None:
    roadmap = CareerRoadmap.objects.create(owner=user_a, title="Plan", target_role="Backend")
    milestone = RoadmapMilestone.objects.create(roadmap=roadmap, title="Learn Docker", position=1)
    response = client_a.patch(
        f"{API}/career/milestones/{milestone.pk}/",
        {"status": "done"},
        format="json",
    )
    assert response.status_code == 200, response.content
    note = Notification.objects.get(owner=user_a)
    assert note.title == "Milestone completed"
    assert note.body == "Learn Docker"


def test_repeating_done_does_not_notify_again(client_a: APIClient, user_a: Any) -> None:
    roadmap = CareerRoadmap.objects.create(owner=user_a, title="Plan", target_role="Backend")
    milestone = RoadmapMilestone.objects.create(
        roadmap=roadmap, title="Learn Docker", position=1, status="done"
    )
    client_a.patch(f"{API}/career/milestones/{milestone.pk}/", {"status": "done"}, format="json")
    assert Notification.objects.filter(owner=user_a).count() == 0
