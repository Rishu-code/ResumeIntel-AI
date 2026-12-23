from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import Max, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.career.models import CareerProfile, CareerRoadmap, RoadmapMilestone
from apps.career.serializers import (
    CareerProfileSerializer,
    CareerRoadmapSerializer,
    RoadmapMilestoneSerializer,
)
from apps.notifications.models import Notification
from core.viewsets import OwnedModelViewSet


class CareerProfileView(generics.RetrieveUpdateAPIView):
    """The caller's single career profile. Created on first read."""

    serializer_class = CareerProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self) -> CareerProfile:
        profile, _ = CareerProfile.objects.get_or_create(user=self.request.user)
        return profile

    @extend_schema(tags=["career"])
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return Response(CareerProfileSerializer(self.get_object()).data)

    @extend_schema(tags=["career"])
    def patch(self, request: Request, *args: object, **kwargs: object) -> Response:
        profile = self.get_object()
        serializer = CareerProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class CareerRoadmapViewSet(OwnedModelViewSet):
    serializer_class = CareerRoadmapSerializer
    search_fields = ["title", "target_role"]
    filterset_fields = ["status"]
    ordering_fields = ["created_at", "target_date", "title"]

    def get_queryset(self) -> QuerySet[CareerRoadmap]:
        base = CareerRoadmap.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)


class RoadmapMilestoneViewSet(OwnedModelViewSet):
    serializer_class = RoadmapMilestoneSerializer
    owner_lookup = "roadmap__owner"
    filterset_fields = ["roadmap", "status"]
    search_fields = ["title", "description"]
    ordering = ["position"]
    ordering_fields = ["position", "due_date"]

    def get_queryset(self) -> QuerySet[RoadmapMilestone]:
        base = RoadmapMilestone.objects.select_related("roadmap")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(roadmap__owner=user)

    def perform_create(self, serializer: Any) -> None:
        # Next position is computed under a lock on the roadmap row when the client omits it.
        with transaction.atomic():
            roadmap = serializer.validated_data["roadmap"]
            CareerRoadmap.objects.select_for_update().get(pk=roadmap.pk)
            if "position" not in serializer.validated_data:
                last = RoadmapMilestone.objects.filter(roadmap=roadmap).aggregate(
                    last=Max("position")
                )["last"]
                serializer.validated_data["position"] = (last or 0) + 1
            serializer.save()

    def perform_update(self, serializer: Any) -> None:
        """Tells the owner when a milestone is marked done (progress update)."""
        was_done = serializer.instance.status == RoadmapMilestone.Status.DONE
        milestone = serializer.save()
        if not was_done and milestone.status == RoadmapMilestone.Status.DONE:
            Notification.objects.create(
                owner=self.request.user,
                kind=Notification.Kind.SYSTEM,
                title="Milestone completed",
                body=milestone.title[:500],
            )
