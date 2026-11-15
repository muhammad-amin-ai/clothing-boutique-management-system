"""Request-context middleware.

* Assigns every request an ID (X-Request-ID) and returns it in the response.
* Catches unhandled exceptions and returns the standard JSON 500 error.

This middleware sits *inside* CORSMiddleware, so even 500 responses carry CORS
headers and the browser shows the real error instead of a misleading CORS failure.
"""

import logging
import re
import uuid

from fastapi import Request, Response

from app.core.error_handlers import error_response

logger = logging.getLogger(__name__)

REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


async def request_context_middleware(request: Request, call_next) -> Response:
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    # Client-supplied IDs are only trusted if they are short and log-safe.
    request_id = incoming if _SAFE_REQUEST_ID.match(incoming) else uuid.uuid4().hex
    request.state.request_id = request_id

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error [request_id=%s] %s %s", request_id, request.method, request.url.path)
        response = error_response(
            request, 500, "internal_error", "An unexpected error occurred. Please try again later."
        )

    response.headers[REQUEST_ID_HEADER] = request_id
    return response
