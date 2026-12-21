"""Read-only shapes for the knowledge base API. Only approved sources ever reach these."""

from __future__ import annotations

from rest_framework import serializers

from apps.knowledge.models import KnowledgeSource


class KnowledgeSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = KnowledgeSource
        fields = ["slug", "title", "publisher", "url", "licence", "approved_at"]
        read_only_fields = fields


class KnowledgeSearchQuerySerializer(serializers.Serializer):
    q = serializers.CharField(max_length=300, trim_whitespace=True)
    limit = serializers.IntegerField(min_value=1, max_value=10, default=3)


class KnowledgeHitSerializer(serializers.Serializer):
    source_id = serializers.CharField()
    chunk_id = serializers.CharField()
    text = serializers.CharField()
    licence = serializers.CharField()
    url = serializers.CharField(allow_blank=True)
    matched_terms = serializers.ListField(child=serializers.CharField())
