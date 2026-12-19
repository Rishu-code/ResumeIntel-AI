"""Standard success envelope.

Successful responses from the versioned API look like:

    {"data": <payload>, "meta": {"request_id": "..."}}

Paginated lists add pagination details under meta:

    {"data": [...], "meta": {"request_id": "...", "pagination": {...}}}

Error responses are already shaped as {"error": {...}} by core.exceptions and pass through
unchanged. Endpoints that must return plain JSON (health probes) set their own renderer.
"""

from __future__ import annotations

from typing import Any

from rest_framework.renderers import JSONRenderer

from core.logging import NO_REQUEST_ID, request_id_var


def _request_id() -> str | None:
    value = request_id_var.get()
    return None if value == NO_REQUEST_ID else value


class EnvelopeJSONRenderer(JSONRenderer):
    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: dict[str, Any] | None = None,
    ) -> bytes:
        response = (renderer_context or {}).get("response")
        status_code = getattr(response, "status_code", 200)

        if data is None or status_code >= 400:
            return super().render(data, accepted_media_type, renderer_context)
        if isinstance(data, dict) and "data" in data and "meta" in data:
            return super().render(data, accepted_media_type, renderer_context)

        meta: dict[str, Any] = {"request_id": _request_id()}
        if isinstance(data, dict) and set(data.keys()) == {"results", "pagination"}:
            body = {"data": data["results"], "meta": {**meta, "pagination": data["pagination"]}}
        else:
            body = {"data": data, "meta": meta}
        return super().render(body, accepted_media_type, renderer_context)
