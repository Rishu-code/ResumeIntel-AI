from django.contrib import admin

from apps.accounts.models import AuditLog, User, UserProfile


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Staff can see and deactivate accounts. Passwords are never editable here."""

    list_display = [
        "email",
        "is_active",
        "is_staff",
        "admin_role",
        "email_verified_at",
        "date_joined",
    ]
    list_filter = ["is_active", "is_staff"]
    search_fields = ["email"]
    ordering = ["email"]
    # admin_role is read-only here: granting it is a super-administrator action in the API
    # (audited), so a staff login cannot promote itself from this page.
    readonly_fields = [
        "id",
        "password",
        "admin_role",
        "email_verified_at",
        "date_joined",
        "last_login",
        "updated_at",
    ]
    exclude = ["first_name", "last_name"]
    fields = [
        "id",
        "email",
        "password",
        "is_active",
        "is_staff",
        "is_superuser",
        "admin_role",
        "email_verified_at",
        "groups",
        "user_permissions",
        "date_joined",
        "last_login",
        "updated_at",
    ]

    def has_add_permission(self, request: object) -> bool:
        return False  # accounts are created through the registration API, which hashes passwords


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "display_name", "timezone", "locale", "marketing_opt_in"]
    search_fields = ["user__email", "display_name"]
    list_select_related = ["user"]
    readonly_fields = ["user"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Append-only. Staff can read entries; nothing can be added, changed or deleted here."""

    list_display = ["created_at", "action", "actor", "object_type", "ip_address"]
    list_filter = ["action", "object_type"]
    search_fields = ["action", "object_id"]
    readonly_fields = [
        "actor",
        "action",
        "object_type",
        "object_id",
        "metadata",
        "ip_address",
        "created_at",
    ]
    list_select_related = ["actor"]

    def has_add_permission(self, request: object) -> bool:
        return False

    def has_change_permission(self, request: object, obj: object | None = None) -> bool:
        return False

    def has_delete_permission(self, request: object, obj: object | None = None) -> bool:
        return False
