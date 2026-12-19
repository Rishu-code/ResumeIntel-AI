from __future__ import annotations

from django.db.models import QuerySet
from rest_framework import serializers

from apps.blog.models import BlogCategory, BlogPost, BlogTag
from core.viewsets import PublicReadOnlyViewSet


class BlogCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BlogCategory
        fields = ["id", "name", "slug"]
        read_only_fields = fields


class BlogTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlogTag
        fields = ["id", "name", "slug"]
        read_only_fields = fields


class BlogPostListSerializer(serializers.ModelSerializer):
    category = BlogCategorySerializer(read_only=True)
    tags = BlogTagSerializer(many=True, read_only=True)

    class Meta:
        model = BlogPost
        fields = ["id", "title", "slug", "excerpt", "category", "tags", "published_at"]
        read_only_fields = fields


class BlogPostDetailSerializer(BlogPostListSerializer):
    class Meta(BlogPostListSerializer.Meta):
        fields = [*BlogPostListSerializer.Meta.fields, "body", "updated_at"]
        read_only_fields = fields


class BlogPostViewSet(PublicReadOnlyViewSet):
    """Published posts only. Drafts are never returned, even to staff, by this API."""

    lookup_field = "slug"
    filterset_fields = ["category__slug", "tags__slug"]
    search_fields = ["title", "excerpt"]
    ordering = ["-published_at"]
    ordering_fields = ["published_at", "title"]

    def get_queryset(self) -> QuerySet[BlogPost]:
        return (
            BlogPost.objects.filter(status=BlogPost.Status.PUBLISHED)
            .select_related("category")
            .prefetch_related("tags")
        )

    def get_serializer_class(self) -> type[serializers.ModelSerializer]:
        return BlogPostDetailSerializer if self.action == "retrieve" else BlogPostListSerializer


class BlogCategoryViewSet(PublicReadOnlyViewSet):
    serializer_class = BlogCategorySerializer
    queryset = BlogCategory.objects.all()
    lookup_field = "slug"
    ordering = ["name"]
    ordering_fields = ["name"]


class BlogTagViewSet(PublicReadOnlyViewSet):
    serializer_class = BlogTagSerializer
    queryset = BlogTag.objects.all()
    lookup_field = "slug"
    ordering = ["name"]
    ordering_fields = ["name"]
