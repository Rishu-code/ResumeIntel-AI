"""Global API error handling.

Every error response from the API has the same shape:

    {"error": {"code": "...", "message": "...", "details": {...} | null, "request_id": "..."}}

Unexpected exceptions are logged with a traceback and returned as a generic 500, so internal
details never leak to clients.
"""

from __future__ import annotations

import logging
from typing import Any

from rest_framework import exceptions as drf_exceptions
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from core.logging import NO_REQUEST_ID, request_id_var

logger = logging.getLogger("core.exceptions")

_CODE_BY_EXCEPTION: dict[type[Exception], str] = {
    drf_exceptions.ValidationError: "validation_error",
    drf_exceptions.ParseError: "parse_error",
    drf_exceptions.NotAuthenticated: "not_authenticated",
    drf_exceptions.AuthenticationFailed: "authentication_failed",
    drf_exceptions.PermissionDenied: "permission_denied",
    drf_exceptions.NotFound: "not_found",
    drf_exceptions.MethodNotAllowed: "method_not_allowed",
    drf_exceptions.NotAcceptable: "not_acceptable",
    drf_exceptions.UnsupportedMediaType: "unsupported_media_type",
    drf_exceptions.Throttled: "rate_limited",
    drf_exceptions.APIException: "api_error",
}


def build_error_body(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    request_id = request_id_var.get()
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": None if request_id == NO_REQUEST_ID else request_id,
        }
    }


def _code_for(exc: Exception, status_code: int) -> str:
    explicit = getattr(exc, "error_code", None)  # domain errors name their own code
    if explicit:
        return str(explicit)
    for exc_type, code in _CODE_BY_EXCEPTION.items():
        if isinstance(exc, exc_type):
            return code
    return f"http_{status_code}"


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)

    if response is None:
        logger.exception("Unhandled exception while processing API request", exc_info=exc)
        return Response(
            build_error_body("internal_error", "An unexpected error occurred."),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = _code_for(exc, response.status_code)
    data = response.data

    if isinstance(exc, drf_exceptions.ValidationError):
        message = "Request validation failed."
        details = data if isinstance(data, dict) else {"non_field_errors": data}
    elif isinstance(data, dict) and "detail" in data:
        message = str(data["detail"])
        details = None
    else:
        message = str(exc.detail) if isinstance(exc, drf_exceptions.APIException) else str(exc)
        details = None

    response.data = build_error_body(code, message, details)
    return response
