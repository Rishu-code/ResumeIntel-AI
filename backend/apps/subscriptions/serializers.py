from __future__ import annotations

from rest_framework import serializers

from apps.subscriptions.models import Subscription, UsageRecord


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = [
            "id",
            "plan",
            "status",
            "current_period_start",
            "current_period_end",
            "created_at",
        ]
        read_only_fields = fields


class UsageRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsageRecord
        fields = ["id", "feature", "period_start", "count"]
        read_only_fields = fields
