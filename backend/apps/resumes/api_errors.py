"""API error type for resume workflows. The code is used by the error envelope and the frontend."""

from __future__ import annotations

from rest_framework.exceptions import APIException

from apps.resumes.parsing.errors import ERROR_MESSAGES

STATUS_BY_CODE: dict[str, int] = {
    "unsupported_format": 415,
    "file_too_large": 413,
    "empty_file": 400,
    "file_missing": 409,
    "parse_in_progress": 409,
    "not_parsed": 409,
    "resume_deleted": 404,
    "queue_unavailable": 503,
}


class ResumeApiError(APIException):
    def __init__(self, code: str, message: str | None = None) -> None:
        self.error_code = code
        self.status_code = STATUS_BY_CODE.get(code, 422)
        self.default_detail = message or ERROR_MESSAGES.get(code, ERROR_MESSAGES["parse_failed"])
        super().__init__(detail=self.default_detail, code=code)
