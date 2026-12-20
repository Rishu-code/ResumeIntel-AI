"""Dashboard data from stored rows only. Averages use each resume's latest completed analysis."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta
from typing import Any

from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.models import ResumeAnalysis, ResumeIssue, ResumeReport
from apps.analysis.scoring.model import CATEGORIES, Severity


def latest_completed_per_resume(user: Any) -> list[ResumeAnalysis]:
    rows = (
        ResumeAnalysis.objects.filter(
            owner=user,
            status=ResumeAnalysis.Status.COMPLETED,
            resume_version__resume__deleted_at__isnull=True,
        )
        .select_related("score", "resume_version__resume")
        .order_by("resume_version__resume_id", "-created_at")
    )
    seen: set[str] = set()
    latest: list[ResumeAnalysis] = []
    for analysis in rows:
        resume_id = str(analysis.resume_version.resume_id)
        if resume_id not in seen:
            seen.add(resume_id)
            latest.append(analysis)
    return latest


def _completed(user: Any) -> list[ResumeAnalysis]:
    return list(
        ResumeAnalysis.objects.filter(
            owner=user,
            status=ResumeAnalysis.Status.COMPLETED,
            resume_version__resume__deleted_at__isnull=True,
        )
        .select_related("score", "resume_version__resume")
        .order_by("created_at")
    )


def _title(analysis: ResumeAnalysis) -> str:
    return analysis.resume_version.resume.title


class DashboardOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request: Request) -> Response:
        user = request.user
        from apps.resumes.models import Resume

        latest = latest_completed_per_resume(user)
        overalls = [a.score.overall for a in latest]
        open_high = ResumeIssue.objects.filter(
            analysis__in=latest,
            severity__in=[Severity.CRITICAL, Severity.HIGH],
        ).count()
        recent = _completed(user)[::-1][:5]
        return Response(
            {
                "resume_count": Resume.objects.filter(owner=user).count(),
                "analysis_count": ResumeAnalysis.objects.filter(
                    owner=user, status=ResumeAnalysis.Status.COMPLETED
                ).count(),
                "report_count": ResumeReport.objects.filter(owner=user).count(),
                "scored_resume_count": len(latest),
                "average_overall": round(sum(overalls) / len(overalls), 1) if overalls else None,
                "open_critical_high_issues": open_high,
                "resumes": [
                    {
                        "resume_id": str(a.resume_version.resume_id),
                        "title": _title(a),
                        "overall": a.score.overall,
                        "confidence": a.score.confidence,
                        "analyzed_at": a.created_at.isoformat(),
                    }
                    for a in sorted(latest, key=lambda a: a.created_at, reverse=True)[:20]
                ],
                "recent_analyses": [
                    {
                        "analysis_id": str(a.pk),
                        "resume_id": str(a.resume_version.resume_id),
                        "title": _title(a),
                        "overall": a.score.overall,
                        "created_at": a.created_at.isoformat(),
                    }
                    for a in recent
                ],
            }
        )


class DashboardAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request: Request) -> Response:
        user = request.user
        completed = _completed(user)
        latest = latest_completed_per_resume(user)

        history = [
            {
                "analysis_id": str(a.pk),
                "resume_id": str(a.resume_version.resume_id),
                "title": _title(a),
                "created_at": a.created_at.isoformat(),
                "overall": a.score.overall,
                "confidence": a.score.confidence,
            }
            for a in completed[-100:]
        ]

        cutoff = timezone.now().date() - timedelta(days=29)
        per_day: Counter[str] = Counter(
            a.created_at.date().isoformat() for a in completed if a.created_at.date() >= cutoff
        )
        activity = [
            {
                "date": (cutoff + timedelta(days=offset)).isoformat(),
                "analyses": per_day.get((cutoff + timedelta(days=offset)).isoformat(), 0),
            }
            for offset in range(30)
        ]

        category_sums: defaultdict[str, list[float]] = defaultdict(list)
        for a in latest:
            for name in CATEGORIES:
                score = a.score.category_scores.get(name, {}).get("score")
                if score is not None:
                    category_sums[name].append(score)
        category_averages = {
            name: round(sum(values) / len(values), 1)
            for name, values in category_sums.items()
            if values
        }

        severity_counts = Counter(
            ResumeIssue.objects.filter(analysis__in=latest)
            .exclude(severity=Severity.PASSED)
            .values_list("severity", flat=True)
        )
        return Response(
            {
                "score_history": history,
                "activity_by_day": activity,
                "category_averages": category_averages,
                "severity_distribution": {
                    s: severity_counts.get(s, 0)
                    for s in (Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW)
                },
            }
        )
