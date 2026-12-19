"""Shared serializers."""

from rest_framework import serializers


class EmptyBodySerializer(serializers.Serializer):
    """For endpoints that take no request body. Gives the OpenAPI schema an explicit shape."""
