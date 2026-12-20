"""Runs the LangGraph resume pipeline for one resume version and records each agent step.

The score is the deterministic engine's. The optional LLM proposes wording only, and the critic
checks every proposal. AgentExecution rows hold agent names, timings and exception class names.
They never hold resume or job text.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from ai.agents.rewriter import llm_proposer
from ai.graphs.resume_pipeline import PipelineDeps, build_resume_pipeline
from apps.analysis.models import AgentExecution
from apps.analysis.services import score_resume_version
from apps.jobs.matching.matcher import DISCLAIMER as MATCH_DISCLAIMER
from apps.jobs.matching.matcher import match_text

PIPELINE_VERSION = "1.0.0"
DISCLAIMER = (
    "Suggestions are proposals for you to accept, edit or reject. They are not verified facts. "
    "Scores are estimates produced by ResumeIntel AI from fixed rules, not actual employer ATS "
    "results. " + MATCH_DISCLAIMER
)


def _utc(timestamp: float) -> datetime:
    return datetime.fromtimestamp(timestamp, tz=UTC)


def run_resume_pipeline(
    *,
    owner: Any,
    resume_version: Any,
    target_job: Any | None = None,
    use_llm: bool = False,
) -> dict[str, Any]:
    proposer = None
    model_name = ""
    if use_llm:
        # Raises ImproperlyConfigured when no key is set; the view turns that into a 409.
        from ai.config import get_ai_config
        from ai.llm import build_chat_model

        proposer = llm_proposer(build_chat_model(temperature=0))
        model_name = get_ai_config().gemini_model

    def ats_fn(_text: str) -> dict[str, Any]:
        report = score_resume_version(resume_version, target_job)
        return {
            "overall": report.overall,
            "overall_precise": report.overall_precise,
            "confidence": report.confidence,
            "issues": [
                {
                    "issue_id": f.issue_id,
                    "rule_code": f.rule_code,
                    "message": f.message,
                    "source_text": f.source_text,
                }
                for f in report.issues
            ],
        }

    def match_fn(title: str, job_text: str, text: str) -> dict[str, Any]:
        result = match_text(title, job_text, text)
        return {
            "score": result["score"],
            "matched_skills": result["matched_skills"],
            "missing_required_skills": result["missing_required_skills"],
            "missing_preferred_skills": result["missing_preferred_skills"],
            "disclaimer": result["disclaimer"],
        }

    def recorder(name: str, started: float, finished: float, error: str) -> None:
        AgentExecution.objects.create(
            owner=owner,
            agent_name=name,
            status=AgentExecution.Status.FAILED if error else AgentExecution.Status.SUCCEEDED,
            model_name=model_name if name == "rewrite" else "",
            started_at=_utc(started),
            finished_at=_utc(finished),
            error_summary=error[:500],
        )

    deps = PipelineDeps(
        ats_fn=ats_fn,
        match_fn=match_fn if target_job is not None else None,
        proposer=proposer,
        recorder=recorder,
    )
    graph = build_resume_pipeline(deps)
    state = graph.invoke(
        {
            "resume_text": resume_version.content_text or "",
            "job_title": target_job.title if target_job is not None else "",
            "job_text": target_job.raw_text if target_job is not None else "",
            "steps": [],
            "errors": [],
            "suggestions": [],
            "passes": 0,
        }
    )
    return _summarise(state)


def _summarise(state: dict[str, Any]) -> dict[str, Any]:
    latest: dict[str, dict[str, Any]] = {}
    rejected: list[dict[str, Any]] = []
    for suggestion in state.get("suggestions", []):
        entry = {
            "original": suggestion["text"],
            "proposed": suggestion["proposed"],
            "status": suggestion["status"],
            "reasons": suggestion["reasons"],
            "origin": suggestion["origin"],
            "issue_ids": suggestion["issue_ids"],
            "new_numbers": suggestion.get("new_numbers", []),
            "new_skills": suggestion.get("new_skills", []),
            "new_names": suggestion.get("new_names", []),
        }
        if suggestion["status"] == "rejected":
            rejected.append(entry)
        else:
            latest[suggestion["text"]] = entry
    errors = state.get("errors", [])
    ats = state.get("ats") or {}
    return {
        "status": "failed" if errors else "completed",
        "errors": errors,
        "steps": state.get("steps", []),
        "ats": {
            "overall": ats.get("overall"),
            "overall_precise": ats.get("overall_precise"),
            "confidence": ats.get("confidence"),
            "issues": ats.get("issues", []),
        },
        "match": state.get("match"),
        "suggestions": list(latest.values()),
        "rejected": rejected,
        "methodology": {
            "pipeline_version": PIPELINE_VERSION,
            "scores_from": "deterministic_engine",
            "llm_used": any(s["origin"] == "proposer" for s in state.get("suggestions", [])),
            "rewrites_checked_by": "critic",
        },
        "disclaimer": DISCLAIMER,
    }
