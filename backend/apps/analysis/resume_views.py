"""Resume-scoped scoring endpoints. Every lookup is limited to resumes the caller owns."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.analysis.models import ResumeAnalysis, ResumeIssue, ResumeRecommendation
from apps.analysis.scoring.engine import confidence_band
from apps.analysis.scoring.model import DISCLAIMER, Severity
from apps.analysis.serializers import (
    ResumeAnalysisSerializer,
    ResumeIssueSerializer,
    ResumeRecommendationSerializer,
)
from apps.analysis.services import run_analysis
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume, ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


class ScoringApiError(APIException):
    def __init__(self, code: str, status_code: int, message: str) -> None:
        self.error_code = code
        self.status_code = status_code
        self.default_detail = message
        super().__init__(detail=message, code=code)


class AnalyzeRequestSerializer(serializers.Serializer):
    target_job = OwnedPrimaryKeyRelatedField(
        model=JobDescription,
        scope=lambda user: JobDescription.objects.filter(owner=user),
        required=False,
        allow_null=True,
    )


class ScoreResponseSerializer(serializers.Serializer):
    analysis_id = serializers.UUIDField()
    resume_version_id = serializers.UUIDField()
    overall = serializers.IntegerField()
    confidence = serializers.IntegerField()
    confidence_band = serializers.CharField()
    category_scores = serializers.JSONField()
    methodology = serializers.JSONField()
    formula_version = serializers.CharField()
    disclaimer = serializers.CharField()


def _owned_resume(request: Request, pk: str) -> Resume:
    return get_object_or_404(Resume.objects.filter(owner=request.user), pk=pk)


def _latest_version(resume: Resume) -> ResumeVersion:
    version = resume.versions.order_by("-version_number").first()
    if version is None:
        raise ScoringApiError("no_version", 409, "This resume has no text version to analyse.")
    return version


def _latest_completed(resume: Resume) -> ResumeAnalysis:
    analysis = (
        ResumeAnalysis.objects.filter(
            resume_version__resume=resume, status=ResumeAnalysis.Status.COMPLETED
        )
        .select_related("score", "resume_version")
        .order_by("-created_at")
        .first()
    )
    if analysis is None:
        raise ScoringApiError(
            "analysis_not_found", 404, "No completed analysis exists for this resume yet."
        )
    return analysis


class _ResumeScopedAPIView(APIView):
    permission_classes = [IsAuthenticated]


class ResumeAnalyzeView(_ResumeScopedAPIView):
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "analysis"

    @extend_schema(request=AnalyzeRequestSerializer, responses=ResumeAnalysisSerializer)
    def post(self, request: Request, pk: str) -> Response:
        """Score the latest version of this resume, optionally against a saved job description."""
        resume = _owned_resume(request, pk)
        body = AnalyzeRequestSerializer(data=request.data, context={"request": request})
        body.is_valid(raise_exception=True)
        version = _latest_version(resume)
        analysis = run_analysis(
            owner=request.user,
            resume_version=version,
            target_job=body.validated_data.get("target_job"),
        )
        return Response(ResumeAnalysisSerializer(analysis).data, status=status.HTTP_201_CREATED)


class ResumeAnalysisView(_ResumeScopedAPIView):
    @extend_schema(responses=ResumeAnalysisSerializer)
    def get(self, request: Request, pk: str) -> Response:
        """Latest completed analysis for this resume, with score, issues and recommendations."""
        analysis = _latest_completed(_owned_resume(request, pk))
        return Response(ResumeAnalysisSerializer(analysis).data)


class ResumeScoresView(_ResumeScopedAPIView):
    @extend_schema(responses=ScoreResponseSerializer)
    def get(self, request: Request, pk: str) -> Response:
        """Category scores, overall score, confidence and the scoring methodology used."""
        analysis = _latest_completed(_owned_resume(request, pk))
        score = analysis.score
        payload: dict[str, Any] = {
            "analysis_id": analysis.pk,
            "resume_version_id": analysis.resume_version_id,
            "overall": score.overall,
            "confidence": score.confidence,
            "confidence_band": confidence_band(score.confidence),
            "category_scores": score.category_scores,
            "methodology": score.methodology,
            "formula_version": score.formula_version,
            "disclaimer": DISCLAIMER,
        }
        return Response(payload)


class ResumeIssuesView(generics.ListAPIView):
    """Issues from the latest completed analysis. Filter with ?severity= and ?category=."""

    serializer_class = ResumeIssueSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self) -> QuerySet[ResumeIssue]:
        if getattr(self, "swagger_fake_view", False):
            return ResumeIssue.objects.none()
        resume = _owned_resume(self.request, self.kwargs["pk"])
        analysis = _latest_completed(resume)
        queryset = ResumeIssue.objects.filter(analysis=analysis).select_related("section")
        severity = self.request.query_params.get("severity")
        if severity:
            if severity not in Severity.ALL:
                raise ScoringApiError("invalid_severity", 400, "Unknown severity filter.")
            queryset = queryset.filter(severity=severity)
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category=category)
        return queryset.order_by("issue_id")


class ResumeRecommendationsView(generics.ListAPIView):
    serializer_class = ResumeRecommendationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self) -> QuerySet[ResumeRecommendation]:
        if getattr(self, "swagger_fake_view", False):
            return ResumeRecommendation.objects.none()
        resume = _owned_resume(self.request, self.kwargs["pk"])
        analysis = _latest_completed(resume)
        return ResumeRecommendation.objects.filter(analysis=analysis).order_by(
            "priority", "-created_at"
        )
