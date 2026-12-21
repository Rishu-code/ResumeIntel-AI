"""Score trend across resume versions (FR-601). Reads stored analyses; it never scores anything."""

from __future__ import annotations

from typing import Any

from apps.analysis.models import ResumeAnalysis
from apps.resumes.models import Resume

TREND_LIMIT = 10


def version_trend(resume: Resume, limit: int = TREND_LIMIT) -> list[dict[str, Any]]:
    """The last `limit` versions, oldest first. Each point holds its latest completed score.

    A version that was never analysed still appears, with overall set to None, so gaps are visible.
    """
    versions = list(resume.versions.order_by("-version_number")[:limit])
    points: list[dict[str, Any]] = []
    for version in reversed(versions):
        analysis = (
            ResumeAnalysis.objects.filter(
                resume_version=version,
                status=ResumeAnalysis.Status.COMPLETED,
                score__isnull=False,
            )
            .select_related("score")
            .order_by("-completed_at", "-created_at")
            .first()
        )
        score = analysis.score if analysis is not None else None
        points.append(
            {
                "version_id": str(version.pk),
                "version_number": version.version_number,
                "created_at": version.created_at.isoformat(),
                "source": version.source,
                "analysis_id": str(analysis.pk) if analysis is not None else None,
                "overall": score.overall if score is not None else None,
                "confidence": score.confidence if score is not None else None,
                "formula_version": score.formula_version if score is not None else "",
            }
        )
    return points
