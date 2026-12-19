from django.contrib import admin

from apps.payments.models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["owner", "amount_minor", "currency", "status", "provider", "created_at"]
    list_filter = ["status", "provider"]
    readonly_fields = [
        "owner",
        "subscription",
        "provider",
        "provider_reference",
        "amount_minor",
        "currency",
        "status",
    ]

    def has_add_permission(self, request: object) -> bool:
        return False
