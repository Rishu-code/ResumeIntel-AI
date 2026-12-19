"""Role-based permissions for administrative endpoints.

Administrative roles are checked here. Subscription plans are checked with
apps.accounts.entitlements.plan_for, never with these classes.
"""

from __future__ import annotations

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView


class IsAdministrator(BasePermission):
    message = "Administrator access is required."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user: Any = request.user
        return bool(user and user.is_authenticated and user.is_administrator)


class IsSuperAdministrator(BasePermission):
    message = "Super administrator access is required."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user: Any = request.user
        return bool(user and user.is_authenticated and user.is_super_administrator)
