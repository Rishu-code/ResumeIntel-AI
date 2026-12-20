"""Heatmap and version comparison endpoints. Owner-scoped; invalid ids are a 400, not a 500."""

from __future__ import annotations

import uuid
from typing import Any

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.heatmap import IssueRef, classify_lines, compare_counts, compare_texts
from apps.analysis.models import ResumeAnalysis
from apps.analysis.resume_views import ScoringApiError, _owned_resume
from apps.resumes.models import ResumeVersion

LEGEND = {
    "high_priority": "Red: critical or high-priority issue",
    "needs_improvement": "Yellow: medium-priority issue",
    "optimization": "Blue: low-priority optimisation opportunity",
    "strong": "Green: numbered action bullet with no open issue",
    "neutral": "No highlight",
}


def _uuid_param(raw: str, name: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except ValueError as exc:
        raise ScoringApiError(
            "invalid_" + name, 400, f"'{name}' must be a valid version id."
        ) from exc


def _latest_completed_for(version: ResumeVersion) -> ResumeAnalysis | None:
    return (
        ResumeAnalysis.objects.filter(
            resume_version=version, status=ResumeAnalysis.Status.COMPLETED
        )
        .select_related("score")
        .order_by("-created_at")
        .first()
    )


def _score_summary(analysis: ResumeAnalysis | None) -> dict[str, Any] | None:
    if analysis is None or not hasattr(analysis, "score"):
        return None
    return {
        "analysis_id": str(analysis.pk),
        "overall": analysis.score.overall,
        "confidence": analysis.score.confidence,
    }


class ResumeHeatmapView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request: Request, pk: str) -> Response:
        """Line-level highlights for one version, using its latest completed analysis."""
        resume = _owned_resume(request, pk)
        versions = resume.versions.all()
        raw = request.query_params.get("version")
        if raw:
            version = versions.filter(pk=_uuid_param(raw, "version")).first()
            if version is None:
                raise ScoringApiError(
                    "version_not_found", 404, "This version does not belong to the resume."
                )
        else:
            version = versions.order_by("-version_number").first()
            if version is None:
                raise ScoringApiError("no_version", 409, "This resume has no text version yet.")
        analysis = _latest_completed_for(version)
        issues: list[IssueRef] = []
        details: dict[str, dict[str, Any]] = {}
        if analysis is not None:
            for stored in analysis.issues.exclude(severity="passed"):
                issues.append(
                    IssueRef(
                        stored.issue_id,
                        stored.severity,
                        stored.message,
                        stored.source_text,
                        stored.evidence_ref,
                    )
                )
                details[stored.issue_id] = {
                    "severity": stored.severity,
                    "category": stored.category,
                    "message": stored.message,
                    "explanation": stored.explanation,
                    "suggestion": stored.suggestion,
                    "source_text": stored.source_text,
                    "score_impact": str(stored.score_impact),
                }
        lines = classify_lines(version.content_text or "", issues)
        counts = {key: 0 for key in LEGEND}
        for line in lines:
            counts[str(line["status"])] += 1
        return Response(
            {
                "version_id": str(version.pk),
                "analysis_id": str(analysis.pk) if analysis else None,
                "analysis_required": analysis is None,
                "lines": lines,
                "counts": counts,
                "legend": LEGEND,
                "issues": details,
                "coordinates_available": False,
            }
        )


class ResumeCompareView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request: Request, pk: str) -> Response:
        """Line diff between two versions. Defaults to the latest against the one before."""
        resume = _owned_resume(request, pk)
        ordered = list(resume.versions.order_by("version_number"))
        if len(ordered) < 2:
            raise ScoringApiError("not_enough_versions", 409, "Two versions are needed to compare.")
        by_id = {str(v.pk): v for v in ordered}
        to_raw = request.query_params.get("to")
        from_raw = request.query_params.get("from")
        to_version = ordered[-1] if not to_raw else by_id.get(str(_uuid_param(to_raw, "to")))
        if to_version is None:
            raise ScoringApiError(
                "version_not_found", 404, "The 'to' version does not belong to the resume."
            )
        if from_raw:
            from_version = by_id.get(str(_uuid_param(from_raw, "from")))
            if from_version is None:
                raise ScoringApiError(
                    "version_not_found", 404, "The 'from' version does not belong to the resume."
                )
        else:
            index = ordered.index(to_version)
            if index == 0:
                raise ScoringApiError(
                    "not_enough_versions", 409, "Choose an older version to compare from."
                )
            from_version = ordered[index - 1]
        operations = compare_texts(from_version.content_text or "", to_version.content_text or "")
        return Response(
            {
                "from_version": str(from_version.pk),
                "to_version": str(to_version.pk),
                "from_number": from_version.version_number,
                "to_number": to_version.version_number,
                "operations": operations,
                "counts": compare_counts(operations),
                "scores": {
                    "from": _score_summary(_latest_completed_for(from_version)),
                    "to": _score_summary(_latest_completed_for(to_version)),
                },
            }
        )
