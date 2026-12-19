from __future__ import annotations

from django.db.models import QuerySet

from apps.skills.models import Skill, UserSkill
from apps.skills.serializers import SkillSerializer, UserSkillSerializer
from core.viewsets import OwnedModelViewSet, PublicReadOnlyViewSet


class SkillViewSet(PublicReadOnlyViewSet):
    """Public skill catalogue. Anyone can read it; only staff can change it in the admin."""

    serializer_class = SkillSerializer
    queryset = Skill.objects.all()
    search_fields = ["name", "aliases"]
    filterset_fields = ["category"]
    ordering = ["name"]
    ordering_fields = ["name"]


class UserSkillViewSet(OwnedModelViewSet):
    serializer_class = UserSkillSerializer
    filterset_fields = ["source", "skill"]
    search_fields = ["skill__name"]
    ordering_fields = ["created_at", "proficiency"]

    def get_queryset(self) -> QuerySet[UserSkill]:
        base = UserSkill.objects.select_related("skill")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)
