"""Application exceptions.

Services raise these; the handlers in ``error_handlers.py`` turn them into
consistent JSON error responses. Messages must be safe to show to end users.
"""

from typing import Any


class AppError(Exception):
    status_code: int = 500
    code: str = "internal_error"
    default_message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, *, details: Any | None = None) -> None:
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    default_message = "The requested resource was not found."


class ConflictError(AppError):
    """Duplicate data or a state conflict (e.g. unique constraint)."""

    status_code = 409
    code = "conflict"
    default_message = "The request conflicts with existing data."


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"
    default_message = "Authentication is required."


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"
    default_message = "You do not have permission to perform this action."


class BusinessRuleError(AppError):
    """A valid request that violates a business rule (e.g. insufficient stock)."""

    status_code = 422
    code = "business_rule_violation"
    default_message = "The request violates a business rule."


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "service_unavailable"
    default_message = "The service is temporarily unavailable."
