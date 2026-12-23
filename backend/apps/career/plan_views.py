"""Learning plan API (Phase 17). Stateless: the plan is computed from the request and not stored.

POST /api/v1/career/learning-plans/ takes one of the user's job matches plus the user's settings
and returns the gap analysis, the skill radar, the dependency graph, the weekly plan and the
project recommendations.
"""

from __future__ import annotations

from typing import Any

from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.career import learning_graph as graph
from apps.career.learning_plan import (
    DURATIONS,
    EXPERIENCE_LEVELS,
    LEARNING_STYLES,
    PlanConfig,
    build_plan,
)
from apps.career.models import LearningResource
from apps.career.project_engine import recommend_projects
from apps.jobs.models import JobMatch

DISCLAIMER = (
    "Plans and estimates are produced by fixed rules. Learning hours are estimates, not measured "
    "times. Resources are shown only when staff have verified them."
)


class LearningPlanRequestSerializer(serializers.Serializer):
    job_match = serializers.UUIDField()
    duration_days = serializers.IntegerField()
    study_hours_per_week = serializers.IntegerField(min_value=1, max_value=40)
    experience_level = serializers.ChoiceField(choices=EXPERIENCE_LEVELS)
    learning_style = serializers.ChoiceField(choices=LEARNING_STYLES)
    existing_skills = serializers.ListField(
        child=serializers.CharField(max_length=60), max_length=60, required=False, default=list
    )
    target_role = serializers.CharField(max_length=120, required=False, allow_blank=True)

    def validate_duration_days(self, value: int) -> int:
        if value not in DURATIONS:
            raise serializers.ValidationError("Choose 30, 60, 90 or 180 days.")
        return value


def _verified_resources() -> dict[str, list[str]]:
    rows = LearningResource.objects.filter(status=LearningResource.Status.VERIFIED).select_related(
        "skill"
    )
    found: dict[str, list[str]] = {}
    for row in rows.order_by("title"):
        found.setdefault(row.skill.name.strip().lower(), []).append(f"{row.title} ({row.provider})")
    return found


def _dependency_graph(order: list[dict[str, Any]], have: set[str]) -> dict[str, Any]:
    nodes = [item["skill"] for item in order]
    planned = set(nodes)
    edges = [
        {"from": pre, "to": skill}
        for skill in nodes
        for pre in graph.prerequisites_of(skill)
        if pre in planned or pre in have
    ]
    return {"nodes": nodes, "edges": edges}


class LearningPlanView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=LearningPlanRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        body = LearningPlanRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        match = get_object_or_404(JobMatch, pk=data["job_match"], owner=request.user)
        config = PlanConfig(
            duration_days=data["duration_days"],
            study_hours_per_week=data["study_hours_per_week"],
            experience_level=data["experience_level"],
            learning_style=data["learning_style"],
        )
        result = match.result or {}
        existing = data.get("existing_skills", [])

        analysis = graph.analyse(result, existing)
        have = set(analysis["existing_skills"])
        lists = graph.gap_lists(result)
        targets: dict[str, int] = {}
        for skill in lists["missing_mandatory"]:
            if skill not in have:
                targets[skill] = graph.REQUIRED_PRIORITY
        for skill in lists["missing_preferred"]:
            if skill not in have and skill not in targets:
                targets[skill] = graph.PREFERRED_PRIORITY

        order = graph.learning_order(targets, have)
        resources = _verified_resources()
        projects = recommend_projects(set(targets), have)
        plan = build_plan(
            order,
            have,
            config,
            lambda skill: resources.get(skill, []),
            projects,
        )
        return Response(
            {
                "job_match": str(match.pk),
                "target_role": data.get("target_role", ""),
                "config": {
                    "duration_days": config.duration_days,
                    "study_hours_per_week": config.study_hours_per_week,
                    "experience_level": config.experience_level,
                    "learning_style": config.learning_style,
                },
                "analysis": analysis,
                "radar": graph.radar(result, existing),
                "dependency_graph": _dependency_graph(order, have),
                "plan": plan,
                "projects": projects,
                "disclaimer": DISCLAIMER,
            }
        )
