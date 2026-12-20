from django.contrib import admin

from apps.seo.models import Redirect, RolePage, SEOPage


@admin.register(SEOPage)
class SEOPageAdmin(admin.ModelAdmin):
    list_display = ["path", "title", "noindex"]
    list_filter = ["noindex"]
    search_fields = ["path", "title"]


@admin.register(Redirect)
class RedirectAdmin(admin.ModelAdmin):
    list_display = ["source_path", "target_path", "status_code", "is_active"]
    list_filter = ["status_code", "is_active"]
    search_fields = ["source_path", "target_path"]


@admin.register(RolePage)
class RolePageAdmin(admin.ModelAdmin):
    list_display = ["title", "role_name", "path", "status", "published_at"]
    list_filter = ["status"]
    search_fields = ["title", "role_name", "path"]
    prepopulated_fields = {"slug": ("role_name",)}
