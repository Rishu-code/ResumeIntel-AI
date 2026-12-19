"""Analysis workflow. `run_analysis` scores one resume version synchronously and stores the result.

Scoring is deterministic and cheap, so it runs inside the request rather than through Celery.
Each run creates a new analysis row, so results are never overwritten.
"""

from __future__ import annotations

import logging
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.analysis.models import (
    ResumeAnalysis,
    ResumeEvidence,
    ResumeIssue,
    ResumeRecommendation,
    ResumeScore,
)
from apps.analysis.scoring.config import ScoringConfig
from apps.analysis.scoring.document import build_document
from apps.analysis.scoring.engine import ScoringReport, score_document
from apps.analysis.scoring.model import RUBRIC_VERSION, Severity
from apps.analysis.scoring.relevance import build_job_context
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record

logger = logging.getLogger(__name__)


def _job_context(target_job: Any | None) -> Any | None:
    if target_job is None:
        return None
    requirements = list(target_job.requirements.select_related("skill"))
    return build_job_context(
        title=target_job.title,
        raw_text=target_job.raw_text,
        required_skills=[r.skill.name for r in requirements if r.is_required and r.skill_id],
        optional_skills=[r.skill.name for r in requirements if not r.is_required and r.skill_id],
    )


def score_resume_version(resume_version: Any, target_job: Any | None = None) -> ScoringReport:
    sections = list(resume_version.sections.values("kind", "heading", "position", "body"))
    doc = build_document(resume_version.content_text or "", sections)
    parse_result = getattr(resume_version, "parse_result", None)
    extraction = parse_result.overall_confidence if parse_result is not None else None
    return score_document(
        doc,
        job=_job_context(target_job),
        config=ScoringConfig.from_settings(),
        extraction_confidence=extraction,
    )


def _persist(analysis: ResumeAnalysis, resume_version: Any, report: ScoringReport) -> None:
    first_section: dict[str, Any] = {}
    for section in resume_version.sections.order_by("position"):
        first_section.setdefault(section.kind, section)

    ResumeScore.objects.create(
        analysis=analysis,
        overall=report.overall,
        category_scores={c: r.as_dict() for c, r in report.categories.items()},
        formula_version=RUBRIC_VERSION,
        confidence=report.confidence,
        methodology=report.methodology,
    )
    issue_rows: dict[str, ResumeIssue] = {}
    for finding in report.findings:
        section = first_section.get(finding.section_kind) if finding.section_kind else None
        issue_rows[finding.issue_id] = ResumeIssue.objects.create(
            analysis=analysis,
            issue_id=finding.issue_id,
            severity=finding.severity,
            category=finding.category,
            rule_code=finding.rule_code,
            confidence=finding.confidence,
            message=finding.message[:500],
            explanation=finding.explanation,
            suggestion=finding.suggestion,
            source_text=finding.source_text[:500],
            evidence_ref=finding.evidence_ref[:120],
            score_impact=finding.score_impact,
            section=section,
        )
        if finding.severity != Severity.PASSED and finding.source_text:
            ResumeEvidence.objects.create(
                analysis=analysis,
                source_section=section,
                claim=finding.message[:500],
                quote=finding.source_text[:500],
                verified=True,
            )
    for rec in report.recommendations:
        first_issue = issue_rows.get(rec["issue_ids"][0])
        ResumeRecommendation.objects.create(
            analysis=analysis,
            issue=first_issue,
            priority=rec["priority"],
            title=rec["title"][:200],
            body=rec["body"][:2000],
        )


def run_analysis(*, owner: Any, resume_version: Any, target_job: Any | None) -> ResumeAnalysis:
    analysis = ResumeAnalysis.objects.create(
        owner=owner,
        resume_version=resume_version,
        target_job=target_job,
        status=ResumeAnalysis.Status.RUNNING,
        engine_version=RUBRIC_VERSION,
        started_at=timezone.now(),
    )
    record_usage(owner, UsageRecord.Feature.RESUME_ANALYSIS)
    record("analysis.queued", actor=owner, obj=analysis)
    try:
        report = score_resume_version(resume_version, target_job)
        with transaction.atomic():
            _persist(analysis, resume_version, report)
            analysis.status = ResumeAnalysis.Status.COMPLETED
            analysis.completed_at = timezone.now()
            analysis.save(update_fields=["status", "completed_at", "updated_at"])
        record("analysis.completed", actor=owner, obj=analysis)
    except Exception:
        logger.exception("Analysis %s failed", analysis.pk)
        ResumeAnalysis.objects.filter(pk=analysis.pk).update(
            status=ResumeAnalysis.Status.FAILED, error_code="engine_error"
        )
        analysis.refresh_from_db()
    return analysis


# Kept for the existing /analyses/ endpoint; it now produces a completed result.
queue_analysis = run_analysis
