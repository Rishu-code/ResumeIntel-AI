"""Endpoint for the LangGraph resume pipeline: POST /resumes/{id}/agent-pipeline/."""

from __future__ import annotations

from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.analysis.agent_services import run_resume_pipeline
from apps.jobs.models import JobDescription
from apps.resumes.models import Resume
from core.fields import OwnedPrimaryKeyRelatedField


class AgentApiError(APIException):
    def __init__(self, code: str, status_code: int, message: str) -> None:
        self.error_code = code
        self.status_code = status_code
        self.default_detail = message
        super().__init__(detail=message, code=code)


class AgentPipelineRequestSerializer(serializers.Serializer):
    target_job = OwnedPrimaryKeyRelatedField(
        model=JobDescription,
        scope=lambda user: JobDescription.objects.filter(owner=user),
        required=False,
        allow_null=True,
    )
    use_llm = serializers.BooleanField(default=False)


class ResumePipelineView(APIView):
    """Runs the pipeline on the latest version. The LLM is used only when `use_llm` is true."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "analysis"

    @extend_schema(request=AgentPipelineRequestSerializer, responses={200: OpenApiTypes.OBJECT})
    def post(self, request: Request, pk: str) -> Response:
        resume = get_object_or_404(Resume.objects.filter(owner=request.user), pk=pk)
        serializer = AgentPipelineRequestSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        version = resume.versions.order_by("-version_number").first()
        if version is None:
            raise AgentApiError("no_version", 409, "This resume has no text version to process.")
        try:
            result = run_resume_pipeline(
                owner=request.user,
                resume_version=version,
                target_job=serializer.validated_data.get("target_job"),
                use_llm=serializer.validated_data["use_llm"],
            )
        except ImproperlyConfigured as exc:
            raise AgentApiError(
                "llm_not_configured", 409, "The AI model is not configured on this server."
            ) from exc
        return Response(result, status=200)
