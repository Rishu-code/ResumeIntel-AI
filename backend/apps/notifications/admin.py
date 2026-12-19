from django.contrib import admin

from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "kind", "read_at", "created_at"]
    list_filter = ["kind"]
    list_select_related = ["owner"]
    readonly_fields = ["owner", "kind", "title", "body", "read_at", "created_at"]

    def has_add_permission(self, request: object) -> bool:
        return False
