from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.blog.models import BlogPost
from apps.seo.models import Redirect, RolePage, SEOPage
from apps.seo.structured_data import role_page_jsonld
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


class RolePageListSerializer(serializers.ModelSerializer):
    class Meta:
        model = RolePage
        fields = [
            "id",
            "slug",
            "path",
            "role_name",
            "title",
            "h1",
            "meta_description",
            "published_at",
        ]
        read_only_fields = fields


class RolePageDetailSerializer(RolePageListSerializer):
    structured_data = serializers.SerializerMethodField()

    class Meta(RolePageListSerializer.Meta):
        fields = [*RolePageListSerializer.Meta.fields, "intro", "faq", "structured_data"]
        read_only_fields = fields

    def get_structured_data(self, obj: RolePage) -> list[dict[str, Any]]:
        return role_page_jsonld(obj)


class RolePageViewSet(PublicReadOnlyViewSet):
    """Published role checker pages only (FR-701). Drafts are never returned."""

    lookup_field = "slug"
    filterset_fields = ["role_name"]
    search_fields = ["role_name", "title"]
    ordering = ["role_name"]
    ordering_fields = ["role_name", "published_at"]

    def get_queryset(self) -> QuerySet[RolePage]:
        return RolePage.objects.filter(status=RolePage.Status.PUBLISHED)

    def get_serializer_class(self) -> type[serializers.ModelSerializer]:
        return RolePageDetailSerializer if self.action == "retrieve" else RolePageListSerializer


class SitemapEntriesView(APIView):
    """Indexable paths for the sitemap: public SEO pages, published role pages and posts."""

    permission_classes = [AllowAny]

    @extend_schema(responses={200: None}, tags=["seo"])
    def get(self, request: Request) -> Response:
        entries: list[dict[str, Any]] = [
            {"path": page.path, "lastmod": page.updated_at}
            for page in SEOPage.objects.filter(noindex=False)
        ]
        entries += [
            {"path": role.path, "lastmod": role.updated_at}
            for role in RolePage.objects.filter(status=RolePage.Status.PUBLISHED)
        ]
        entries += [
            {"path": f"/blog/{post.slug}", "lastmod": post.updated_at}
            for post in BlogPost.objects.filter(status=BlogPost.Status.PUBLISHED)
        ]
        entries.sort(key=lambda entry: entry["path"])
        return Response(entries)
