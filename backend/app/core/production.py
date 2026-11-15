"""Small production-boundary protections that do not require extra dependencies."""

import logging
import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.core.error_handlers import error_response

logger = logging.getLogger(__name__)
REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


async def production_boundary_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Attach safe request context and reject oversized requests before parsing their body."""
    settings = request.app.state.settings
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    request_id = incoming if _SAFE_REQUEST_ID.fullmatch(incoming) else uuid.uuid4().hex
    request.state.request_id = request_id

    content_length = request.headers.get("content-length")
    if content_length:
        try:
            body_size = int(content_length)
        except ValueError:
            body_size = settings.max_request_body_bytes + 1
        if body_size > settings.max_request_body_bytes:
            response = error_response(
                request,
                413,
                "request_too_large",
                "The request body exceeds the configured limit.",
            )
            response.headers[REQUEST_ID_HEADER] = request_id
            return response

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error [request_id=%s] %s %s", request_id, request.method, request.url.path)
        response = error_response(
            request,
            500,
            "internal_error",
            "An unexpected error occurred. Please try again later.",
        )

    response.headers[REQUEST_ID_HEADER] = request_id
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cache-Control", "no-store")
    if settings.is_production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response
