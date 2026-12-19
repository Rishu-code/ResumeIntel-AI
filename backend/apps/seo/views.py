from __future__ import annotations

from django.db.models import QuerySet
from rest_framework import serializers

from apps.seo.models import Redirect, SEOPage
from core.viewsets import PublicReadOnlyViewSet


class SEOPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SEOPage
        fields = ["id", "path", "title", "meta_description", "canonical_url", "noindex"]
        read_only_fields = fields


class RedirectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Redirect
        fields = ["id", "source_path", "target_path", "status_code"]
        read_only_fields = fields


class SEOPageViewSet(PublicReadOnlyViewSet):
    """Metadata for public pages. Look up a page with ?path=/resume-analyzer."""

    serializer_class = SEOPageSerializer
    filterset_fields = ["path", "noindex"]
    ordering = ["path"]
    ordering_fields = ["path"]

    def get_queryset(self) -> QuerySet[SEOPage]:
        return SEOPage.objects.all()


class RedirectViewSet(PublicReadOnlyViewSet):
    """Active redirects only, so retired paths are never exposed."""

    serializer_class = RedirectSerializer
    filterset_fields = ["source_path"]
    ordering = ["source_path"]
    ordering_fields = ["source_path"]

    def get_queryset(self) -> QuerySet[Redirect]:
        return Redirect.objects.filter(is_active=True)
