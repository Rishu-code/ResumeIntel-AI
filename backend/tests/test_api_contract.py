import re

import pytest
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.test import APIClient, APIRequestFactory

from core.exceptions import custom_exception_handler
from core.logging import request_id_var


@pytest.fixture
def client() -> APIClient:
    return APIClient()


def test_unknown_api_version_returns_error_envelope(client: APIClient) -> None:
    response = client.get("/api/v9/health/live/")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert set(body["error"]) == {"code", "message", "details", "request_id"}


def test_request_id_is_echoed_when_valid(client: APIClient) -> None:
    response = client.get("/healthz/", HTTP_X_REQUEST_ID="client-req-0001")
    assert response["X-Request-ID"] == "client-req-0001"


def test_request_id_is_generated_when_missing_or_invalid(client: APIClient) -> None:
    response = client.get("/healthz/", HTTP_X_REQUEST_ID="bad id with spaces")
    assert re.fullmatch(r"[0-9a-f]{32}", response["X-Request-ID"])


def test_cors_allows_frontend_origin(client: APIClient) -> None:
    response = client.get("/healthz/", HTTP_ORIGIN="http://localhost:3000")
    assert response["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert response["Access-Control-Allow-Credentials"] == "true"


def test_cors_preflight_allows_request_id_header(client: APIClient) -> None:
    response = client.options(
        "/api/v1/health/live/",
        HTTP_ORIGIN="http://localhost:3000",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS="x-request-id",
    )
    assert "x-request-id" in response["Access-Control-Allow-Headers"].lower()


def test_cors_rejects_unknown_origin(client: APIClient) -> None:
    response = client.get("/healthz/", HTTP_ORIGIN="https://evil.example")
    assert "Access-Control-Allow-Origin" not in response


def test_validation_error_is_wrapped_with_field_details() -> None:
    exc = ValidationError({"email": ["This field is required."]})
    response = custom_exception_handler(exc, {"request": APIRequestFactory().get("/")})
    assert response is not None
    assert response.status_code == 400
    assert response.data["error"]["code"] == "validation_error"
    assert response.data["error"]["details"] == {"email": ["This field is required."]}


def test_not_found_is_wrapped_without_details() -> None:
    response = custom_exception_handler(NotFound("Resume not found."), {})
    assert response is not None
    assert response.data["error"] == {
        "code": "not_found",
        "message": "Resume not found.",
        "details": None,
        "request_id": None,
    }


def test_request_id_appears_in_error_envelope() -> None:
    token = request_id_var.set("req-abcdef12")
    try:
        response = custom_exception_handler(NotFound(), {})
    finally:
        request_id_var.reset(token)
    assert response is not None
    assert response.data["error"]["request_id"] == "req-abcdef12"


def test_unhandled_exception_returns_generic_500() -> None:
    response = custom_exception_handler(RuntimeError("secret internal detail"), {})
    assert response is not None
    assert response.status_code == 500
    assert response.data["error"]["code"] == "internal_error"
    assert "secret internal detail" not in str(response.data)
