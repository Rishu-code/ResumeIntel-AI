"""Admin base class for private user content: view-only, with content fields hidden."""

from __future__ import annotations

from typing import Any

from django.contrib import admin
from django.http import HttpRequest


class PrivateContentAdmin(admin.ModelAdmin):
    """Shows metadata only. Subclasses list content fields in `private_fields`; those are hidden."""

    private_fields: tuple[str, ...] = ()

    def get_exclude(self, request: HttpRequest, obj: Any | None = None) -> list[str] | None:
        return list(self.private_fields) or None

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any | None = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any | None = None) -> bool:
        return False
