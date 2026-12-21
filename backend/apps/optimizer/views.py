"""Optimizer endpoints. Every query is scoped to the requesting user's resumes."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.jobs.models import JobDescription
from apps.optimizer.errors import OptimizerError
from apps.optimizer.models import OptimizationRun, OptimizationSuggestion
from apps.optimizer.services import apply_run, compare_run, create_run, decide, export_version
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


def _suggestion_out(s: OptimizationSuggestion) -> dict[str, Any]:
    return {
        "id": str(s.pk),
        "position": s.position,
        "original": s.original_text,
        "proposed": s.proposed_text,
        "critic_status": s.critic_status,
        "critic_reasons": s.critic_reasons,
        "issue_ids": s.issue_ids,
        "origin": s.origin,
        "decision": s.decision,
        "final_text": s.final_text,
        "decided_at": s.decided_at,
    }


def _run_out(run: OptimizationRun, include_suggestions: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": str(run.pk),
        "resume_version_id": str(run.resume_version_id),
        "status": run.status,
        "pipeline_version": run.pipeline_version,
        "methodology": run.methodology,
        "result_version_id": str(run.result_version_id) if run.result_version_id else None,
        "applied_at": run.applied_at,
        "created_at": run.created_at,
    }
    if include_suggestions:
        data["suggestions"] = [_suggestion_out(s) for s in run.suggestions.all()]
    return data


class CreateRunSerializer(serializers.Serializer):
    resume_version = OwnedPrimaryKeyRelatedField(
        model=ResumeVersion,
        scope=lambda user: ResumeVersion.objects.filter(
            resume__owner=user, resume__deleted_at__isnull=True
        ),
    )
    target_job = OwnedPrimaryKeyRelatedField(
        model=JobDescription,
        scope=lambda user: JobDescription.objects.filter(owner=user),
        required=False,
        allow_null=True,
    )
    use_llm = serializers.BooleanField(default=False)


class DecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=OptimizationSuggestion.Decision.choices)
    final_text = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    confirm_new_facts = serializers.BooleanField(default=False)


class _OwnedRunMixin:
    permission_classes = [IsAuthenticated]

    def _run(self, request: Request, pk: str) -> OptimizationRun:
        return get_object_or_404(
            OptimizationRun.objects.select_related("resume_version__resume"),
            pk=pk,
            owner=request.user,
        )


class RunListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "analysis"

    @extend_schema(operation_id="optimizations_list", responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request) -> Response:
        runs = OptimizationRun.objects.filter(owner=request.user).prefetch_related("suggestions")
        return Response([_run_out(r) for r in runs])

    @extend_schema(request=CreateRunSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request: Request) -> Response:
        serializer = CreateRunSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        try:
            run = create_run(
                owner=request.user,
                resume_version=serializer.validated_data["resume_version"],
                target_job=serializer.validated_data.get("target_job"),
                use_llm=serializer.validated_data["use_llm"],
            )
        except ImproperlyConfigured as exc:
            raise OptimizerError(
                "llm_not_configured", 409, "The AI model is not configured on this server."
            ) from exc
        return Response(_run_out(run), status=201)


class RunDetailView(_OwnedRunMixin, APIView):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request, pk: str) -> Response:
        return Response(_run_out(self._run(request, pk)))


class SuggestionDecisionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=DecisionSerializer, responses={200: OpenApiTypes.OBJECT})
    def patch(self, request: Request, pk: str) -> Response:
        suggestion = get_object_or_404(
            OptimizationSuggestion.objects.select_related("run"),
            pk=pk,
            run__owner=request.user,
        )
        serializer = DecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        updated = decide(
            suggestion=suggestion,
            decision=data["decision"],
            final_text=data.get("final_text", ""),
            confirm_new_facts=data["confirm_new_facts"],
        )
        return Response(_suggestion_out(updated))


class ApplyRunView(_OwnedRunMixin, APIView):
    @extend_schema(request=None, responses={201: OpenApiTypes.OBJECT})
    def post(self, request: Request, pk: str) -> Response:
        run = self._run(request, pk)
        result = apply_run(owner=request.user, run=run)
        return Response(
            {
                "version_id": str(result["version"].pk),
                "version_number": result["version"].version_number,
                "applied_suggestion_ids": result["applied"],
                "unmatched_suggestion_ids": result["unmatched"],
            },
            status=201,
        )


class CompareRunView(_OwnedRunMixin, APIView):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request, pk: str) -> Response:
        return Response(compare_run(self._run(request, pk)))


class ExportVersionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request: Request, pk: str) -> HttpResponse:
        version = get_object_or_404(
            ResumeVersion.objects.filter(resume__owner=request.user),
            pk=pk,
        )
        fmt = request.query_params.get("file_format", "txt")
        body, content_type, filename = export_version(version, fmt)
        response = HttpResponse(body, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["Cache-Control"] = "private, no-store"
        return response
