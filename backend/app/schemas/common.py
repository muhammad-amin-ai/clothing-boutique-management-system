"""Schemas shared by every API endpoint."""

from typing import Any

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    """Every error response uses this shape."""

    error: ErrorBody
    request_id: str | None = None
