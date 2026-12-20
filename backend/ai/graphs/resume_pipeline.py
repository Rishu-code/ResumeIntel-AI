"""LangGraph resume pipeline (FR-801 / FR-906).

Nodes: parse -> ats -> match (only with a target job) -> rewrite -> critic -> finalize.
The scores come from the deterministic engine passed in as `ats_fn`. No model scores anything.
Rewrites are proposed by `rewrite_bullet` or an optional proposer, and each one goes through the
critic. A rejected proposal is retried once with the rule-based rewriter, which cannot add facts.

Dependencies are injected, so the graph can be run and tested without Django or a network call.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from ai.agents import critic
from ai.agents.rewriter import Proposer, rewrite_bullet

MAX_REWRITE_PASSES = 2
NODES = ("parse", "ats", "match", "rewrite", "critic", "finalize")


class PipelineState(TypedDict, total=False):
    resume_text: str
    has_job: bool
    job_title: str
    job_text: str
    ats: dict[str, Any]
    match: dict[str, Any] | None
    flagged: list[dict[str, Any]]
    suggestions: list[dict[str, Any]]
    passes: int
    steps: list[str]
    errors: list[str]


@dataclass
class PipelineDeps:
    """Everything the graph needs from outside. Tests pass fakes; the service passes real ones."""

    ats_fn: Callable[[str], dict[str, Any]]
    match_fn: Callable[[str, str, str], dict[str, Any]] | None = None
    proposer: Proposer | None = None
    # recorder(agent, started_at, finished_at, error_name_or_empty)
    recorder: Callable[[str, float, float, str], None] | None = None


def _record(deps: PipelineDeps, name: str, started: float, error: str = "") -> None:
    if deps.recorder is not None:
        deps.recorder(name, started, time.time(), error)


def _guarded(deps: PipelineDeps, name: str, fn: Callable[[PipelineState], dict[str, Any]]):
    """Run one node. Failures are recorded by name only and routed to finalize."""

    def run(state: PipelineState) -> dict[str, Any]:
        started = time.time()
        try:
            update = fn(state)
        except Exception as exc:  # every node failure is recorded and surfaced
            _record(deps, name, started, type(exc).__name__)
            errors = [*state.get("errors", []), f"{name}: {type(exc).__name__}"]
            return {"errors": errors, "steps": [*state.get("steps", []), name]}
        _record(deps, name, started)
        return {**update, "steps": [*state.get("steps", []), name]}

    return run


def _route_after_error(state: PipelineState, next_node: str) -> str:
    return "finalize" if state.get("errors") else next_node


def _parse(state: PipelineState) -> dict[str, Any]:
    text = state.get("resume_text", "")
    if not text.strip():
        raise ValueError("empty_resume")
    return {"has_job": bool(state.get("job_text", "").strip())}


def build_resume_pipeline(deps: PipelineDeps):
    """Compile the graph with the given dependencies."""

    def ats(state: PipelineState) -> dict[str, Any]:
        report = deps.ats_fn(state["resume_text"])
        flagged: list[dict[str, Any]] = []
        for issue in report.get("issues", []):
            source = issue.get("source_text", "").strip().lstrip("-*\u2022\u25aa\u25e6 ").strip()
            if source and all(item["text"] != source for item in flagged):
                flagged.append({"text": source, "issue_ids": [issue["issue_id"]]})
            elif source:
                next(i for i in flagged if i["text"] == source)["issue_ids"].append(
                    issue["issue_id"]
                )
        return {"ats": report, "flagged": flagged}

    def match(state: PipelineState) -> dict[str, Any]:
        if deps.match_fn is None:
            raise ValueError("matcher_not_configured")
        return {"match": deps.match_fn(state["job_title"], state["job_text"], state["resume_text"])}

    def rewrite(state: PipelineState) -> dict[str, Any]:
        passes = state.get("passes", 0) + 1
        suggestions = list(state.get("suggestions", []))
        settled = {s["text"] for s in suggestions if s["status"] != critic.REJECTED}
        for item in state.get("flagged", []):
            if item["text"] in settled:
                continue
            proposal: str | None = None
            origin = "rule"
            if deps.proposer is not None and passes == 1:
                proposal = deps.proposer(item["text"])
                origin = "proposer"
            if proposal is None:
                proposal = rewrite_bullet(item["text"])
                origin = "rule"
            if not proposal or proposal == item["text"]:
                continue
            suggestions.append(
                {
                    "text": item["text"],
                    "issue_ids": item["issue_ids"],
                    "proposed": proposal,
                    "origin": origin,
                    "pass": passes,
                    "status": "",
                    "reasons": [],
                }
            )
        return {"suggestions": suggestions, "passes": passes}

    def critic_node(state: PipelineState) -> dict[str, Any]:
        checked: list[dict[str, Any]] = []
        for suggestion in state.get("suggestions", []):
            verdict = critic.check(suggestion["text"], suggestion["proposed"])
            checked.append(
                {
                    **suggestion,
                    "status": verdict.status,
                    "reasons": list(verdict.reasons),
                    "new_numbers": list(verdict.new_numbers),
                    "new_skills": list(verdict.new_skills),
                    "new_names": list(verdict.new_names),
                }
            )
        return {"suggestions": checked}

    def finalize(state: PipelineState) -> dict[str, Any]:
        return {}

    def after_critic(state: PipelineState) -> str:
        if state.get("errors"):
            return "finalize"
        settled = {s["text"] for s in state.get("suggestions", []) if s["status"] != "rejected"}
        pending = [i for i in state.get("flagged", []) if i["text"] not in settled]
        retry = any(s["status"] == "rejected" for s in state.get("suggestions", []))
        if pending and retry and state.get("passes", 0) < MAX_REWRITE_PASSES:
            return "rewrite"
        return "finalize"

    graph = StateGraph(PipelineState)
    graph.add_node("parse", _guarded(deps, "parse", _parse))
    graph.add_node("ats", _guarded(deps, "ats", ats))
    graph.add_node("match", _guarded(deps, "match", match))
    graph.add_node("rewrite", _guarded(deps, "rewrite", rewrite))
    graph.add_node("critic", _guarded(deps, "critic", critic_node))
    graph.add_node("finalize", _guarded(deps, "finalize", finalize))

    graph.set_entry_point("parse")
    graph.add_conditional_edges(
        "parse",
        lambda s: _route_after_error(s, "ats"),
        {"ats": "ats", "finalize": "finalize"},
    )
    graph.add_conditional_edges(
        "ats",
        lambda s: _route_after_error(
            s, "match" if s.get("has_job") and deps.match_fn is not None else "rewrite"
        ),
        {"match": "match", "rewrite": "rewrite", "finalize": "finalize"},
    )
    graph.add_conditional_edges(
        "match",
        lambda s: _route_after_error(s, "rewrite"),
        {"rewrite": "rewrite", "finalize": "finalize"},
    )
    graph.add_conditional_edges(
        "rewrite",
        lambda s: _route_after_error(s, "critic"),
        {"critic": "critic", "finalize": "finalize"},
    )
    graph.add_conditional_edges(
        "critic", after_critic, {"rewrite": "rewrite", "finalize": "finalize"}
    )
    graph.add_edge("finalize", END)
    return graph.compile()
