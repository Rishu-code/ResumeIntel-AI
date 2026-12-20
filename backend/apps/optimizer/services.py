"""Optimizer workflow: create a run from the pipeline, record decisions, apply, compare, export.

Rules that hold throughout:
- Suggestions come from the LangGraph pipeline. Its scores are the deterministic engine's.
- Accepting or editing text that adds a number, name or tool needs `confirm_new_facts`.
- A rewrite the critic rejects cannot be accepted or edited into a version.
- A pair the user rejected for a resume version is not offered again for that version.
- Applying creates a new version. The original version is never changed.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from typing import Any

from django.db import transaction
from django.utils import timezone

from ai.agents.critic import NEEDS_CONFIRMATION, REJECTED, check
from apps.analysis.agent_services import PIPELINE_VERSION, run_resume_pipeline
from apps.analysis.heatmap import compare_counts, compare_texts
from apps.analysis.scoring.document import build_document, sections_from_text
from apps.analysis.scoring.engine import score_document
from apps.analysis.scoring.lexicons import BULLET_MARKER
from apps.analysis.services import score_resume_version
from apps.optimizer.errors import OptimizerError
from apps.optimizer.models import OptimizationRun, OptimizationSuggestion
from apps.resumes.models import ResumeVersion
from apps.resumes.services import create_resume_version
from core.audit import record

Decision = OptimizationSuggestion.Decision
PipelineFn = Callable[..., dict[str, Any]]
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _rejected_pairs(resume_version: ResumeVersion) -> set[tuple[str, str]]:
    rows = OptimizationSuggestion.objects.filter(
        run__resume_version=resume_version, decision=Decision.REJECTED
    ).values_list("original_text", "proposed_text")
    return set(rows)


@transaction.atomic
def create_run(
    *,
    owner: Any,
    resume_version: ResumeVersion,
    target_job: Any | None = None,
    use_llm: bool = False,
    pipeline: PipelineFn | None = None,
) -> OptimizationRun:
    run_pipeline = pipeline or run_resume_pipeline
    result = run_pipeline(
        owner=owner, resume_version=resume_version, target_job=target_job, use_llm=use_llm
    )
    failed = result["status"] != "completed"
    run = OptimizationRun.objects.create(
        owner=owner,
        resume_version=resume_version,
        status=OptimizationRun.Status.FAILED if failed else OptimizationRun.Status.COMPLETED,
        pipeline_version=result["methodology"]["pipeline_version"] or PIPELINE_VERSION,
        methodology={
            **result["methodology"],
            "errors": result["errors"],
            "steps": result["steps"],
            "disclaimer": result["disclaimer"],
        },
    )
    if failed:
        return run
    rejected = _rejected_pairs(resume_version)
    position = 0
    for suggestion in result["suggestions"]:
        if (suggestion["original"], suggestion["proposed"]) in rejected:
            continue
        position += 1
        OptimizationSuggestion.objects.create(
            run=run,
            position=position,
            original_text=suggestion["original"],
            proposed_text=suggestion["proposed"],
            critic_status=suggestion["status"],
            critic_reasons=suggestion["reasons"],
            issue_ids=suggestion["issue_ids"],
            origin=suggestion["origin"],
        )
    record("optimization.created", actor=owner, obj=run, metadata={"suggestions": position})
    return run


def _ensure_open(run: OptimizationRun) -> None:
    if run.result_version_id is not None:
        raise OptimizerError("already_applied", 409, "This run has already produced a version.")


@transaction.atomic
def decide(
    *,
    suggestion: OptimizationSuggestion,
    decision: str,
    final_text: str = "",
    confirm_new_facts: bool = False,
) -> OptimizationSuggestion:
    run = OptimizationRun.objects.select_for_update().get(pk=suggestion.run_id)
    _ensure_open(run)
    if decision == Decision.REJECTED:
        suggestion.decision = Decision.REJECTED
        suggestion.final_text = ""
    elif decision in (Decision.ACCEPTED, Decision.EDITED):
        if decision == Decision.EDITED:
            text = final_text.strip()
            if not text:
                raise OptimizerError("final_text_required", 400, "Enter the text to use.")
        else:
            text = suggestion.proposed_text
        verdict = check(suggestion.original_text, text)
        if verdict.status == REJECTED:
            raise OptimizerError(
                "critic_rejected",
                400,
                "This text was rejected because it adds "
                + ", ".join(verdict.reasons)
                + " that are not in the original.",
            )
        if verdict.status == NEEDS_CONFIRMATION and not confirm_new_facts:
            raise OptimizerError(
                "confirmation_required",
                400,
                "This text adds a name, number or placeholder. Confirm it to continue.",
            )
        suggestion.decision = decision
        suggestion.final_text = text if decision == Decision.EDITED else ""
    else:
        raise OptimizerError("invalid_decision", 400, "Choose accepted, edited or rejected.")
    suggestion.decided_at = timezone.now()
    suggestion.save(update_fields=["decision", "final_text", "decided_at", "updated_at"])
    return suggestion


def _chosen_text(suggestion: OptimizationSuggestion) -> str:
    return (
        suggestion.final_text
        if suggestion.decision == Decision.EDITED
        else suggestion.proposed_text
    )


def replace_lines(
    text: str, suggestions: list[OptimizationSuggestion]
) -> tuple[str, list[str], list[str]]:
    """Replace each suggestion's original line with its chosen text, keeping the bullet marker.

    Returns the new text, the IDs applied and the IDs whose original line was not found.
    """
    lines = text.split("\n")
    used: set[int] = set()
    applied: list[str] = []
    unmatched: list[str] = []
    for suggestion in suggestions:
        found = False
        for index, line in enumerate(lines):
            if index in used:
                continue
            marker = BULLET_MARKER.match(line)
            prefix = line[: marker.end()] if marker else ""
            body = line[marker.end() :] if marker else line
            if body.strip() == suggestion.original_text:
                lines[index] = prefix + _chosen_text(suggestion)
                used.add(index)
                applied.append(str(suggestion.pk))
                found = True
                break
        if not found:
            unmatched.append(str(suggestion.pk))
    return "\n".join(lines), applied, unmatched


def _chosen(run: OptimizationRun) -> list[OptimizationSuggestion]:
    return list(
        run.suggestions.filter(decision__in=[Decision.ACCEPTED, Decision.EDITED]).order_by(
            "position"
        )
    )


@transaction.atomic
def apply_run(*, owner: Any, run: OptimizationRun) -> dict[str, Any]:
    locked = OptimizationRun.objects.select_for_update().get(pk=run.pk)
    _ensure_open(locked)
    chosen = _chosen(locked)
    if not chosen:
        raise OptimizerError("nothing_to_apply", 409, "Accept or edit at least one suggestion.")
    new_text, applied, unmatched = replace_lines(locked.resume_version.content_text, chosen)
    version = create_resume_version(
        resume=locked.resume_version.resume,
        actor=owner,
        source=ResumeVersion.Source.REWRITE_ACCEPTED,
        content_text=new_text,
    )
    locked.result_version = version
    locked.applied_at = timezone.now()
    locked.save(update_fields=["result_version", "applied_at", "updated_at"])
    record(
        "optimization.applied",
        actor=owner,
        obj=locked,
        metadata={"applied": len(applied), "unmatched": len(unmatched)},
    )
    return {"version": version, "applied": applied, "unmatched": unmatched}


def compare_run(run: OptimizationRun) -> dict[str, Any]:
    original = run.resume_version
    old_text = original.content_text
    if run.result_version_id is not None:
        new_version = run.result_version
        new_text = new_version.content_text
        new_report = score_resume_version(new_version)
        preview = False
    else:
        new_version = None
        new_text, _, _ = replace_lines(old_text, _chosen(run))
        new_report = score_document(build_document(new_text))
        preview = True
    old_report = score_resume_version(original)
    ops = compare_texts(old_text, new_text)
    return {
        "preview": preview,
        "original_version_id": str(original.pk),
        "optimised_version_id": str(new_version.pk) if new_version else None,
        "operations": ops,
        "counts": compare_counts(ops),
        "scores": {
            "original": {"overall": old_report.overall, "confidence": old_report.confidence},
            "optimised": {"overall": new_report.overall, "confidence": new_report.confidence},
        },
        "disclaimer": (
            "Scores are estimates produced by ResumeIntel AI from fixed rules, not actual "
            "employer ATS results."
        ),
    }


def export_version(version: ResumeVersion, fmt: str) -> tuple[bytes, str, str]:
    """Return (bytes, content type, filename) for a version as plain text or DOCX."""
    name = f"resume-v{version.version_number}"
    text = version.content_text
    if fmt == "txt":
        return text.encode("utf-8"), "text/plain; charset=utf-8", f"{name}.txt"
    if fmt != "docx":
        raise OptimizerError("invalid_format", 400, "Use format=txt or format=docx.")
    from docx import Document

    headings = {s.heading.strip().lower() for s in sections_from_text(text) if s.kind != "header"}
    document = Document()
    for line in text.split("\n"):
        if not line.strip():
            continue
        paragraph = document.add_paragraph()
        run = paragraph.add_run(line.strip())
        run.bold = line.strip().lower() in headings
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue(), DOCX_TYPE, f"{name}.docx"
