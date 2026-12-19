from django.contrib import admin

from apps.seo.models import Redirect, SEOPage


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
