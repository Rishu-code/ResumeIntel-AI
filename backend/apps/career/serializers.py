from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.career.models import CareerProfile, CareerRoadmap, RoadmapMilestone
from apps.skills.models import Skill
from core.fields import OwnedPrimaryKeyRelatedField

MAX_ROLES = 10


def _roadmaps_for(user: Any) -> Any:
    return CareerRoadmap.objects.filter(owner=user)


class CareerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CareerProfile
        fields = [
            "current_title",
            "years_experience",
            "target_roles",
            "preferred_locations",
            "work_mode",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def validate_target_roles(self, value: list[Any]) -> list[str]:
        if len(value) > MAX_ROLES:
            raise serializers.ValidationError(f"Add at most {MAX_ROLES} target roles.")
        if not all(isinstance(item, str) and 0 < len(item) <= 120 for item in value):
            raise serializers.ValidationError("Each target role must be text up to 120 characters.")
        return value

    def validate_preferred_locations(self, value: list[Any]) -> list[str]:
        if len(value) > MAX_ROLES:
            raise serializers.ValidationError(f"Add at most {MAX_ROLES} locations.")
        if not all(isinstance(item, str) and 0 < len(item) <= 120 for item in value):
            raise serializers.ValidationError("Each location must be text up to 120 characters.")
        return value


class CareerRoadmapSerializer(serializers.ModelSerializer):
    class Meta:
        model = CareerRoadmap
        fields = ["id", "title", "target_role", "status", "target_date", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        request = self.context.get("request")
        title = attrs.get("title")
        status = attrs.get("status", getattr(self.instance, "status", CareerRoadmap.Status.DRAFT))
        if title and request is not None and status != CareerRoadmap.Status.ARCHIVED:
            clash = CareerRoadmap.objects.filter(owner=request.user, title=title).exclude(
                status=CareerRoadmap.Status.ARCHIVED
            )
            if self.instance is not None:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"title": ["You already have an open roadmap with this title."]}
                )
        return attrs


class RoadmapMilestoneSerializer(serializers.ModelSerializer):
    roadmap = OwnedPrimaryKeyRelatedField(model=CareerRoadmap, scope=_roadmaps_for)
    skill = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), allow_null=True, required=False
    )
    position = serializers.IntegerField(min_value=1, required=False)

    class Meta:
        model = RoadmapMilestone
        fields = [
            "id",
            "roadmap",
            "title",
            "description",
            "position",
            "status",
            "due_date",
            "skill",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_validators(self) -> list[Any]:
        # DRF would add a unique-together validator that needs `position`. The position is
        # optional (the view fills it in), so uniqueness is checked in validate() instead.
        return []

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        roadmap = attrs.get("roadmap", getattr(self.instance, "roadmap", None))
        position = attrs.get("position")
        if roadmap is not None and position is not None:
            clash = RoadmapMilestone.objects.filter(roadmap=roadmap, position=position)
            if self.instance is not None:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"position": ["This roadmap already has a milestone at this position."]}
                )
        return attrs
