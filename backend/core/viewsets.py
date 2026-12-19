"""Base viewsets that enforce ownership at the queryset level.

Every queryset is filtered to the requesting user before filters, search or pagination run,
so another user's record is indistinguishable from a missing one (HTTP 404).
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated

COMMON_FILTERS: list[Any] = [DjangoFilterBackend, SearchFilter, OrderingFilter]


class OwnedQuerysetMixin:
    """Restricts a viewset to rows whose `owner_lookup` matches the requesting user."""

    owner_lookup: str = "owner"
    filter_backends = COMMON_FILTERS
    permission_classes = [IsAuthenticated]
    ordering = ["-created_at"]
    ordering_fields = ["created_at", "updated_at"]

    def get_queryset(self) -> QuerySet[Any]:
        base: QuerySet[Any] = super().get_queryset()  # type: ignore[misc]
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user  # type: ignore[attr-defined]
        if not user.is_authenticated:
            return base.none()
        return base.filter(**{self.owner_lookup: user})


class OwnedModelViewSet(OwnedQuerysetMixin, viewsets.ModelViewSet):
    """Full CRUD on records the caller owns. `owner` is set by the server, never by the client."""

    def perform_create(self, serializer: Any) -> None:
        if self.owner_lookup == "owner":
            serializer.save(owner=self.request.user)
        else:
            serializer.save()


class OwnedReadOnlyViewSet(OwnedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    """Read-only listing of the caller's records."""


class OwnedCreateListViewSet(
    OwnedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Create, list and retrieve only. Used for append-style records such as messages."""

    def perform_create(self, serializer: Any) -> None:
        serializer.save(owner=self.request.user)


class PublicReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only content visible without signing in (blog, SEO pages, catalogue)."""

    permission_classes = [AllowAny]
    filter_backends = COMMON_FILTERS
    ordering = ["-created_at"]
    ordering_fields = ["created_at", "updated_at"]
    authentication_classes: list[Any] = []
