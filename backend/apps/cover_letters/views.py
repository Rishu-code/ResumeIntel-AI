from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import QuerySet

from apps.cover_letters.models import CoverLetter
from apps.cover_letters.serializers import CoverLetterSerializer
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record
from core.viewsets import OwnedModelViewSet


class CoverLetterViewSet(OwnedModelViewSet):
    """Drafts and final letters. The body is never written to the audit log."""

    serializer_class = CoverLetterSerializer
    search_fields = ["title"]
    filterset_fields = ["status", "tone", "job"]
    ordering_fields = ["updated_at", "created_at", "title"]

    def get_queryset(self) -> QuerySet[CoverLetter]:
        base = CoverLetter.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    @transaction.atomic
    def perform_create(self, serializer: Any) -> None:
        letter = serializer.save(owner=self.request.user)
        record_usage(self.request.user, UsageRecord.Feature.COVER_LETTER)
        record("cover_letter.created", actor=self.request.user, obj=letter)
