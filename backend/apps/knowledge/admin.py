from django.contrib import admin, messages

from apps.knowledge.models import KnowledgeChunk, KnowledgeSource
from apps.knowledge.services import IngestError, approve_source


class KnowledgeChunkInline(admin.TabularInline):
    model = KnowledgeChunk
    extra = 0


@admin.register(KnowledgeSource)
class KnowledgeSourceAdmin(admin.ModelAdmin):
    list_display = ["slug", "title", "licence", "status", "approved_at"]
    list_filter = ["status"]
    search_fields = ["slug", "title"]
    readonly_fields = ["status", "approved_at"]
    inlines = [KnowledgeChunkInline]
    actions = ["approve"]

    @admin.action(description="Approve selected sources (after checking the licence)")
    def approve(self, request, queryset):
        approved = 0
        for source in queryset.exclude(status=KnowledgeSource.Status.APPROVED):
            try:
                approve_source(source)
                approved += 1
            except IngestError as exc:
                self.message_user(request, f"{source.slug}: {exc}", level=messages.ERROR)
        self.message_user(request, f"Approved {approved} source(s).")
