"""Request-scoped logging context.

The request id is stored in a ContextVar by RequestIDMiddleware and copied onto every log
record by RequestIdFilter, so all lines produced by one request share the same id.
"""

from __future__ import annotations

import logging
from contextvars import ContextVar

NO_REQUEST_ID = "-"

request_id_var: ContextVar[str] = ContextVar("request_id", default=NO_REQUEST_ID)


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True
