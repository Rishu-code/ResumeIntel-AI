from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.skills.models import Skill, UserSkill


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "slug", "category", "aliases"]
        read_only_fields = fields


class UserSkillSerializer(serializers.ModelSerializer):
    skill = serializers.PrimaryKeyRelatedField(queryset=Skill.objects.all())
    skill_name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = UserSkill
        fields = ["id", "skill", "skill_name", "proficiency", "years_used", "source", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        request = self.context.get("request")
        skill = attrs.get("skill")
        if skill is not None and request is not None:
            clash = UserSkill.objects.filter(owner=request.user, skill=skill)
            if self.instance is not None:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"skill": ["This skill is already on your profile."]}
                )
        return attrs
