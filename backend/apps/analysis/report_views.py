"""Report endpoints. Downloads are limited to the owner and never cached by shared caches."""

from __future__ import annotations

from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.analysis.models import ResumeReport
from apps.analysis.report_services import create_report
from apps.analysis.resume_views import _latest_completed, _owned_resume


class ResumeReportSerializer(serializers.ModelSerializer):
    analysis_id = serializers.UUIDField(read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = ResumeReport
        fields = [
            "id",
            "analysis_id",
            "size_bytes",
            "sha256",
            "rubric_version",
            "created_at",
            "download_url",
        ]
        read_only_fields = fields

    def get_download_url(self, obj: ResumeReport) -> str:
        return f"/api/v1/reports/{obj.pk}/download/"


class ResumeReportsView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "export"

    @extend_schema(responses=ResumeReportSerializer(many=True))
    def get(self, request: Request, pk: str) -> Response:
        resume = _owned_resume(request, pk)
        reports = ResumeReport.objects.filter(analysis__resume_version__resume=resume).order_by(
            "-created_at"
        )
        return Response(ResumeReportSerializer(reports, many=True).data)

    @extend_schema(request=None, responses=ResumeReportSerializer)
    def post(self, request: Request, pk: str) -> Response:
        """Generate a PDF for the latest completed analysis of this resume."""
        analysis = _latest_completed(_owned_resume(request, pk))
        report = create_report(owner=request.user, analysis=analysis)
        return Response(ResumeReportSerializer(report).data, status=status.HTTP_201_CREATED)


class ReportDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request: Request, pk: str) -> HttpResponse:
        report = get_object_or_404(ResumeReport, pk=pk, owner=request.user)
        response = FileResponse(
            report.file.open("rb"),
            as_attachment=True,
            filename=f"resumeintel-report-{report.pk}.pdf",
            content_type="application/pdf",
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
