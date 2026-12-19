"""Serializer fields that only accept references to records the caller owns."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from django.db.models import Model, QuerySet
from rest_framework import serializers


class OwnedPrimaryKeyRelatedField(serializers.PrimaryKeyRelatedField):
    """Accepts a primary key only if it belongs to the requesting user.

    `scope(user)` returns the allowed queryset. Any other id fails as "invalid", so the API
    does not reveal whether another user's record exists.
    """

    def __init__(self, model: type[Model], scope: Callable[[Any], QuerySet[Any]], **kwargs: Any):
        self._scope = scope
        super().__init__(queryset=model.objects.all(), **kwargs)

    def get_queryset(self) -> QuerySet[Any]:
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return self.queryset.none()  # type: ignore[union-attr]
        return self._scope(user)
