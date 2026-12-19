from __future__ import annotations

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers

from apps.resumes.models import (
    MAX_RESUME_TEXT_CHARS,
    Resume,
    ResumeFile,
    ResumeParseJob,
    ResumeSection,
    ResumeVersion,
)
from core.fields import OwnedPrimaryKeyRelatedField
from core.validators import validate_not_blank_text


def _active_resumes_for(user: Any):  # type: ignore[no-untyped-def]
    return Resume.objects.filter(owner=user)


def _active_versions_for(user: Any):  # type: ignore[no-untyped-def]
    return ResumeVersion.objects.filter(resume__owner=user, resume__deleted_at__isnull=True)


class ResumeSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeSection
        fields = ["id", "kind", "heading", "body", "position"]
        read_only_fields = fields


class ResumeSectionInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(
        choices=ResumeSection.Kind.choices, default=ResumeSection.Kind.OTHER
    )
    heading = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    body = serializers.CharField(max_length=20_000, required=False, allow_blank=True, default="")


class ResumeFileSerializer(serializers.ModelSerializer):
    available = serializers.SerializerMethodField()

    class Meta:
        model = ResumeFile
        fields = [
            "id",
            "original_name",
            "extension",
            "declared_content_type",
            "size_bytes",
            "sha256",
            "available",
            "created_at",
        ]
        read_only_fields = fields

    def get_available(self, obj: ResumeFile) -> bool:
        return bool(obj.file) and obj.deleted_at is None


class ResumeParseJobSerializer(serializers.ModelSerializer):
    resume = serializers.UUIDField(source="resume_id", read_only=True)
    version = serializers.UUIDField(source="version_id", read_only=True, allow_null=True)

    class Meta:
        model = ResumeParseJob
        fields = [
            "id",
            "resume",
            "version",
            "status",
            "progress",
            "error_code",
            "error_message",
            "created_at",
            "started_at",
            "finished_at",
        ]
        read_only_fields = fields


class ResumeUploadInputSerializer(serializers.Serializer):
    file = serializers.FileField(allow_empty_file=True)
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)


class ResumeSerializer(serializers.ModelSerializer):
    latest_version = serializers.SerializerMethodField()
    source_file = serializers.SerializerMethodField()
    latest_parse_job = serializers.SerializerMethodField()

    class Meta:
        model = Resume
        fields = [
            "id",
            "title",
            "language",
            "latest_version",
            "source_file",
            "latest_parse_job",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "latest_version",
            "source_file",
            "latest_parse_job",
            "created_at",
            "updated_at",
        ]

    def get_latest_version(self, obj: Resume) -> str | None:
        latest = obj.versions.order_by("-version_number").values_list("id", flat=True).first()
        return str(latest) if latest else None

    def get_source_file(self, obj: Resume) -> dict[str, Any] | None:
        source = ResumeFile.objects.filter(resume=obj).first()
        return ResumeFileSerializer(source).data if source else None

    def get_latest_parse_job(self, obj: Resume) -> dict[str, Any] | None:
        job = obj.parse_jobs.order_by("-created_at").first()
        return ResumeParseJobSerializer(job).data if job else None

    def validate_title(self, value: str) -> str:
        validate_not_blank_text(value)
        return value.strip()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        request = self.context.get("request")
        title = attrs.get("title")
        if title and request is not None:
            clash = Resume.objects.filter(owner=request.user, title=title)
            if self.instance is not None:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"title": ["You already have a resume with this title."]}
                )
        return attrs


class ResumeVersionSerializer(serializers.ModelSerializer):
    resume = OwnedPrimaryKeyRelatedField(
        model=Resume,
        scope=_active_resumes_for,
    )
    content_text = serializers.CharField(
        max_length=MAX_RESUME_TEXT_CHARS,
        trim_whitespace=False,
    )
    sections = ResumeSectionSerializer(many=True, read_only=True)
    sections_input = ResumeSectionInputSerializer(many=True, required=False, write_only=True)

    class Meta:
        model = ResumeVersion
        fields = [
            "id",
            "resume",
            "version_number",
            "source",
            "content_text",
            "content_sha256",
            "created_at",
            "sections",
            "sections_input",
        ]
        read_only_fields = ["id", "version_number", "content_sha256", "created_at", "sections"]

    def validate_content_text(self, value: str) -> str:
        validate_not_blank_text(value)
        return value


class ResumeSectionReadSerializer(serializers.ModelSerializer):
    resume_version = serializers.UUIDField(source="version_id", read_only=True)

    class Meta:
        model = ResumeSection
        fields = ["id", "resume_version", "kind", "heading", "body", "position"]
        read_only_fields = fields


class ResumeVersionSummarySerializer(serializers.ModelSerializer):
    parse_confidence = serializers.SerializerMethodField()

    class Meta:
        model = ResumeVersion
        fields = [
            "id",
            "version_number",
            "source",
            "content_sha256",
            "created_at",
            "parse_confidence",
        ]
        read_only_fields = fields

    def get_parse_confidence(self, obj: ResumeVersion) -> float | None:
        try:
            return obj.parse_result.overall_confidence
        except ObjectDoesNotExist:
            return None
