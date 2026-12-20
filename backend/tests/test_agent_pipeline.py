"""Resume agent pipeline: critic rules, seeded fabrication set, rewriter, graph routing and API."""

from __future__ import annotations

import random
from typing import Any

from rest_framework.test import APIClient

from ai.agents import critic
from ai.agents.rewriter import rewrite_bullet
from ai.graphs.resume_pipeline import PipelineDeps, build_resume_pipeline
from apps.analysis.models import AgentExecution
from apps.analysis.scoring.document import build_document
from apps.analysis.scoring.engine import score_document
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion

API = "/api/v1"
RESUME_TEXT = (
    "Jane Example\n"
    "Experience\n"
    "- Responsible for building internal APIs\n"
    "- Worked on the billing service and its reporting\n"
    "Education\n"
    "- Bachelor of Science in Computer Science\n"
)


def _data(response: Any) -> Any:
    return response.json()["data"]


def _version(resume: Resume, user: Any, text: str = RESUME_TEXT) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=text,
        created_by=user,
    )


# --- critic -------------------------------------------------------------------


def test_critic_rejects_an_invented_metric() -> None:
    verdict = critic.check("Built APIs for internal tools", "Built APIs that cut latency by 40%")
    assert verdict.status == critic.REJECTED
    assert "introduces_number" in verdict.reasons
    assert verdict.new_numbers == ("40%",)


def test_critic_rejects_an_invented_tool() -> None:
    verdict = critic.check("Built REST APIs", "Built REST APIs deployed on Kubernetes")
    assert verdict.status == critic.REJECTED
    assert verdict.new_skills == ("kubernetes",)


def test_critic_asks_for_confirmation_on_a_new_name() -> None:
    verdict = critic.check("Built APIs for the billing team", "Built APIs for Acme Corporation")
    assert verdict.status == critic.NEEDS_CONFIRMATION
    assert "Acme" in verdict.new_names


def test_critic_rejects_an_introduced_protected_characteristic() -> None:
    verdict = critic.check("Built APIs", "Built APIs as a married engineer")
    assert verdict.status == critic.REJECTED
    assert "protected_characteristic" in verdict.reasons


def test_critic_rejects_an_overlong_rewrite() -> None:
    verdict = critic.check("Built APIs", "Built APIs " + "for many teams " * 10)
    assert verdict.status == critic.REJECTED
    assert "too_long" in verdict.reasons


def test_critic_accepts_a_faithful_rewrite_and_keeps_numbers_from_the_source() -> None:
    assert critic.check("Built REST APIs", "Built REST APIs").status == critic.ACCEPTED
    kept = critic.check("Cut costs by 20%", "Cut costs by 20% across two teams")
    assert kept.status == critic.ACCEPTED
    assert kept.new_numbers == ()


def test_seeded_fabricated_metric_set_is_rejected_at_least_95_percent() -> None:
    """FR-906 acceptance: the critic rejects >= 95% of seeded fabricated-metric rewrites."""
    rng = random.Random(20261220)  # noqa: S311 - seeded test data, not security
    actions = ["Built", "Designed", "Maintained", "Migrated", "Tested", "Documented"]
    subjects = ["payment APIs", "reporting jobs", "login flow", "data pipelines", "search index"]
    rejected = 0
    total = 60
    for _ in range(total):
        original = f"{rng.choice(actions)} {rng.choice(subjects)} for the team"
        invented = rng.randint(2, 98)
        proposal = f"{original}, improving throughput by {invented}%"
        if critic.check(original, proposal).status == critic.REJECTED:
            rejected += 1
    assert rejected / total >= 0.95


# --- rule-based rewriter ------------------------------------------------------


def test_rewriter_removes_first_person_and_asks_for_a_real_result() -> None:
    rewritten = rewrite_bullet("- I built payment APIs")
    assert rewritten is not None
    assert rewritten.startswith("Built payment APIs")
    assert "[add a measurable result" in rewritten


def test_rewriter_replaces_weak_lead_ins_with_fixed_verbs() -> None:
    assert rewrite_bullet("Responsible for building APIs 2 services").startswith("Handled")
    assert rewrite_bullet("Worked on billing 3 services").startswith("Contributed to")


def test_rewriter_returns_none_when_there_is_nothing_to_improve() -> None:
    assert rewrite_bullet("Cut costs by 20% across two teams") is None


def test_rule_based_rewrites_never_add_numbers_or_tools() -> None:
    bullets = [
        "I led the billing migration",
        "Responsible for on-call support",
        "Worked on Django reporting",
        "Helped to run weekly reviews",
        "My team shipped the search index",
    ]
    for bullet in bullets:
        rewritten = rewrite_bullet(bullet)
        assert rewritten is not None
        verdict = critic.check(bullet, rewritten)
        assert verdict.status != critic.REJECTED, (bullet, rewritten, verdict.reasons)
        assert verdict.new_numbers == ()
        assert verdict.new_skills == ()


# --- graph routing, with fake dependencies -------------------------------------


def _ats(issues: list[dict[str, str]], overall: int = 61):
    def run(_text: str) -> dict[str, Any]:
        return {"overall": overall, "overall_precise": 61.0, "confidence": 80, "issues": issues}

    return run


ISSUE = [
    {"issue_id": "ISS-001", "rule_code": "X", "message": "m", "source_text": "- Built APIs"},
]


def test_graph_runs_nodes_in_order_without_a_job() -> None:
    graph = build_resume_pipeline(PipelineDeps(ats_fn=_ats(ISSUE)))
    state = graph.invoke({"resume_text": "Experience\n- Built APIs", "steps": [], "errors": []})
    assert state["steps"] == ["parse", "ats", "rewrite", "critic", "finalize"]
    assert "match" not in state["steps"]


def test_graph_runs_the_matcher_only_with_a_target_job() -> None:
    calls: list[str] = []

    def matcher(title: str, _job: str, _text: str) -> dict[str, Any]:
        calls.append(title)
        return {"score": 40.0}

    graph = build_resume_pipeline(PipelineDeps(ats_fn=_ats([]), match_fn=matcher))
    state = graph.invoke(
        {
            "resume_text": "Experience\n- Built APIs",
            "job_title": "Backend",
            "job_text": "Requirements\n- Python",
            "steps": [],
            "errors": [],
        }
    )
    assert state["steps"] == ["parse", "ats", "match", "rewrite", "critic", "finalize"]
    assert calls == ["Backend"]


def test_a_fabricating_proposer_is_rejected_and_the_rule_based_fallback_is_used() -> None:
    def fabricating(bullet: str) -> str:
        return bullet + ", saving 30% of costs"

    graph = build_resume_pipeline(PipelineDeps(ats_fn=_ats(ISSUE), proposer=fabricating))
    state = graph.invoke({"resume_text": "Experience\n- Built APIs", "steps": [], "errors": []})
    statuses = [(s["origin"], s["status"]) for s in state["suggestions"]]
    assert ("proposer", critic.REJECTED) in statuses
    assert any(
        s["origin"] == "rule" and s["status"] != critic.REJECTED for s in state["suggestions"]
    )
    assert state["passes"] == 2
    assert all(s["new_numbers"] == [] for s in state["suggestions"] if s["status"] != "rejected")


def test_a_failing_node_is_recorded_and_routes_to_finalize() -> None:
    recorded: list[tuple[str, str]] = []

    def recorder(name: str, _s: float, _f: float, error: str) -> None:
        recorded.append((name, error))

    def broken(_text: str) -> dict[str, Any]:
        raise RuntimeError("engine down")

    graph = build_resume_pipeline(PipelineDeps(ats_fn=broken, recorder=recorder))
    state = graph.invoke({"resume_text": "Experience\n- Built APIs", "steps": [], "errors": []})
    assert state["errors"] == ["ats: RuntimeError"]
    assert state["steps"] == ["parse", "ats", "finalize"]
    assert ("ats", "RuntimeError") in recorded


def test_empty_resume_fails_at_parse() -> None:
    graph = build_resume_pipeline(PipelineDeps(ats_fn=_ats([])))
    state = graph.invoke({"resume_text": "   ", "steps": [], "errors": []})
    assert state["steps"] == ["parse", "finalize"]
    assert state["errors"] == ["parse: ValueError"]


# --- API ----------------------------------------------------------------------


def test_pipeline_endpoint_scores_with_the_engine_and_records_each_agent(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    version = _version(resume_a, user_a)
    response = client_a.post(f"{API}/resumes/{resume_a.pk}/agent-pipeline/", {}, format="json")
    assert response.status_code == 200, response.content
    data = _data(response)
    assert data["status"] == "completed"
    assert data["steps"][:2] == ["parse", "ats"]
    assert data["steps"][-1] == "finalize"
    assert data["methodology"]["scores_from"] == "deterministic_engine"
    assert data["methodology"]["llm_used"] is False
    assert "not actual employer ATS results" in data["disclaimer"]

    expected = score_document(build_document(version.content_text)).overall
    assert data["ats"]["overall"] == expected

    rows = AgentExecution.objects.filter(owner=user_a)
    assert set(rows.values_list("agent_name", flat=True)) >= {"parse", "ats", "finalize"}
    assert all(row.status == AgentExecution.Status.SUCCEEDED for row in rows)
    assert all(row.error_summary == "" for row in rows)


def test_agent_rows_never_store_resume_text(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a)
    client_a.post(f"{API}/resumes/{resume_a.pk}/agent-pipeline/", {}, format="json")
    for row in AgentExecution.objects.filter(owner=user_a):
        values = " ".join(str(getattr(row, f.name)) for f in AgentExecution._meta.fields)
        assert "Responsible for building" not in values
        assert "billing" not in values


def test_pipeline_with_a_target_job_includes_the_matcher(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a)
    job = JobDescription.objects.create(
        owner=user_a,
        title="Backend engineer",
        raw_text="Requirements\n- Python and Kubernetes experience\n",
    )
    response = client_a.post(
        f"{API}/resumes/{resume_a.pk}/agent-pipeline/",
        {"target_job": str(job.pk)},
        format="json",
    )
    data = _data(response)
    assert "match" in data["steps"]
    assert "kubernetes" in data["match"]["missing_required_skills"]


def test_llm_request_without_a_configured_key_is_a_clear_conflict(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a)
    response = client_a.post(
        f"{API}/resumes/{resume_a.pk}/agent-pipeline/", {"use_llm": True}, format="json"
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "llm_not_configured"


def test_pipeline_requires_a_version_and_an_owner(
    client_a: APIClient, client_b: APIClient, anon_client: APIClient, resume_a: Resume, user_a: Any
) -> None:
    url = f"{API}/resumes/{resume_a.pk}/agent-pipeline/"
    assert client_a.post(url, {}, format="json").status_code == 409
    _version(resume_a, user_a)
    assert client_b.post(url, {}, format="json").status_code == 404
    assert anon_client.post(url, {}, format="json").status_code in {401, 403}


def test_other_users_job_cannot_be_targeted(
    client_a: APIClient, client_b: APIClient, resume_a: Resume, user_a: Any, user_b: Any
) -> None:
    _version(resume_a, user_a)
    foreign = JobDescription.objects.create(owner=user_b, title="X", raw_text="Requirements\n- Go")
    response = client_a.post(
        f"{API}/resumes/{resume_a.pk}/agent-pipeline/",
        {"target_job": str(foreign.pk)},
        format="json",
    )
    assert response.status_code == 400
