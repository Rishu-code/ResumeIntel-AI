from __future__ import annotations

from django.db.models import QuerySet
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated

from apps.payments.models import Payment
from core.viewsets import OwnedReadOnlyViewSet


class PaymentSerializer(serializers.ModelSerializer):
    """Exposes amounts and status only. Provider references and card data are never returned."""

    class Meta:
        model = Payment
        fields = ["id", "subscription", "amount_minor", "currency", "status", "created_at"]
        read_only_fields = fields


class PaymentViewSet(OwnedReadOnlyViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "currency"]
    ordering_fields = ["created_at", "amount_minor"]

    def get_queryset(self) -> QuerySet[Payment]:
        base = Payment.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)
