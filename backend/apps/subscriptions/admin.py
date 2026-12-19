from django.contrib import admin

from apps.subscriptions.models import Subscription, UsageRecord


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ["owner", "plan", "status", "current_period_end"]
    list_filter = ["plan", "status"]
    list_select_related = ["owner"]


@admin.register(UsageRecord)
class UsageRecordAdmin(admin.ModelAdmin):
    list_display = ["owner", "feature", "period_start", "count"]
    list_filter = ["feature"]
    readonly_fields = ["owner", "feature", "period_start", "count"]

    def has_add_permission(self, request: object) -> bool:
        return False
