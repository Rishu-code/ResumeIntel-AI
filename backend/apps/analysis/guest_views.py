"""Guest analysis endpoints: POST /api/v1/guest/analyses/ and GET /api/v1/guest/analyses/{id}/."""

from __future__ import annotations

import secrets
from typing import Any

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.guest import (
    GUEST_TOKEN_COOKIE,
    create_guest_analysis,
    hash_client_address,
    hash_guest_token,
    retention_delta,
)
from apps.analysis.models import GuestAnalysis


class GuestAnalysisCreateSerializer(serializers.Serializer):
    resume_text = serializers.CharField(max_length=20000, trim_whitespace=True)


class GuestAnalysisSerializer(serializers.ModelSerializer):
    """Never includes the submitted text. The result is the limited FR-702 score only."""

    class Meta:
        model = GuestAnalysis
        fields = ["id", "status", "result", "created_at", "expires_at"]
        read_only_fields = fields


def _client_ip(request: Request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return ip or None


def _set_guest_cookie(response: HttpResponse, token: str) -> None:
    response.set_cookie(
        GUEST_TOKEN_COOKIE,
        token,
        max_age=int(retention_delta().total_seconds()),
        httponly=True,
        samesite="Lax",
        secure=settings.SESSION_COOKIE_SECURE,
    )


class GuestAnalysisView(APIView):
    """Accepts resume text from someone who is not signed in. Limited per browser and address."""

    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []
    throttle_scope = "guest_analysis"

    @extend_schema(
        request=GuestAnalysisCreateSerializer,
        responses={201: GuestAnalysisSerializer},
        tags=["analysis"],
    )
    def post(self, request: Request) -> Response:
        serializer = GuestAnalysisCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = request.COOKIES.get(GUEST_TOKEN_COOKIE) or secrets.token_urlsafe(32)
        analysis = create_guest_analysis(
            token_hash=hash_guest_token(token),
            ip_hash=hash_client_address(_client_ip(request)),
            resume_text=serializer.validated_data["resume_text"],
        )
        response = Response(GuestAnalysisSerializer(analysis).data, status=status.HTTP_201_CREATED)
        _set_guest_cookie(response, token)
        return response


class GuestAnalysisDetailView(APIView):
    """Status of a guest analysis. Only the browser that submitted it can read it."""

    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []

    @extend_schema(responses={200: GuestAnalysisSerializer}, tags=["analysis"])
    def get(self, request: Request, pk: str) -> Response:
        token = request.COOKIES.get(GUEST_TOKEN_COOKIE)
        if not token:
            raise NotFound()
        analysis = GuestAnalysis.objects.filter(
            pk=pk,
            token_hash=hash_guest_token(token),
            expires_at__gt=timezone.now(),
        ).first()
        if analysis is None:
            # Same answer for "not yours" and "does not exist".
            raise NotFound()
        return Response(GuestAnalysisSerializer(analysis).data)
