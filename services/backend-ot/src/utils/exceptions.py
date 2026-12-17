"""
Custom application exceptions.

Provides a structured way to handle errors across the application layers.
"""

from typing import Any

from fastapi import status


class AppError(Exception):
    """Base class for all application errors."""
    http_status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    # Response headers the error answers with (e.g. WWW-Authenticate on a 401).
    http_headers: dict[str, str] = {}

    def __init__(self, message: str, payload: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.payload = payload


class NotFoundError(AppError):
    """Raised when a requested resource is not found."""
    http_status_code = status.HTTP_404_NOT_FOUND


class ConflictError(AppError):
    """Raised when an operation conflicts with existing data (e.g., duplicate unique field)."""
    http_status_code = status.HTTP_409_CONFLICT


class ValidationError(AppError):
    """Raised when input validation fails in the logic layer."""
    http_status_code = status.HTTP_400_BAD_REQUEST


class InternalError(AppError):
    """Raised for unexpected internal errors."""
    http_status_code = status.HTTP_500_INTERNAL_SERVER_ERROR


class SiteProfileConfigError(AppError):
    """Raised when the site profile registry or a site's profile key is misconfigured."""
    http_status_code = status.HTTP_500_INTERNAL_SERVER_ERROR


class SiteSldNotFoundError(NotFoundError):
    """Raised when a site exists but has no single line diagram yet (404). Its name is the `error`
    code clients check (published in the contract as SldNotFoundDetail), not the message."""


class UnauthorizedError(AppError):
    """Raised when a caller's credentials are missing or wrong (an edge mux's token)."""
    http_status_code = status.HTTP_401_UNAUTHORIZED


class AuthenticationError(UnauthorizedError):
    """Raised when a user's bearer token is missing, malformed, expired or not trusted."""
    http_headers = {"WWW-Authenticate": "Bearer"}


class ForbiddenError(AppError):
    """Raised when the authenticated caller may not do this (role or site access)."""
    http_status_code = status.HTTP_403_FORBIDDEN


class ServiceUnavailableError(AppError):
    """Raised when a dependency needed to answer (e.g. the token issuer's keys) can't be reached."""
    http_status_code = status.HTTP_503_SERVICE_UNAVAILABLE
