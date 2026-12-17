"""
Errors to HTTP responses, in one place.

- `app_error_handler` (registered on the app in `app.py`) answers any AppError a route lets
  through with the class's `http_status_code` and
  `{"detail": {"error": <class name>, "message": ..., **payload}}`.
- `AppErrorRoute` (a router's `route_class`) turns any other unexpected exception raised by an
  endpoint into a logged 500 `{"detail": "An internal server error occurred"}`. HTTPException
  and AppError pass through unchanged.
"""

import functools
import inspect
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException as StarletteHTTPException

from constants.api_errors import API_INTERNAL_ERROR_MESSAGE
from logger import get_logger
from utils.exceptions import AppError


def app_error_detail(error: AppError) -> dict[str, Any]:
    """The `detail` body of an AppError: its class name as `error`, its message, then its payload."""
    detail: dict[str, Any] = {"error": type(error).__name__, "message": error.message}
    if error.payload:
        detail.update(error.payload)
    return detail


async def app_error_handler(_: Request, error: Exception) -> JSONResponse:
    """Answer an AppError with its status code and structured detail."""
    if not isinstance(error, AppError):  # registered for AppError only
        raise error
    return JSONResponse(
        status_code=error.http_status_code,
        content={"detail": app_error_detail(error)},
        headers=error.http_headers or None,
    )


def _with_internal_error(endpoint: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Wrap an async endpoint so an unexpected exception is logged and becomes a plain 500."""
    if not inspect.iscoroutinefunction(endpoint):
        raise TypeError(f"AppErrorRoute needs an async endpoint, got {endpoint!r}")
    endpoint_logger = get_logger(endpoint.__module__)

    @functools.wraps(endpoint)
    async def endpoint_with_internal_error(*args: Any, **kwargs: Any) -> Any:
        try:
            return await endpoint(*args, **kwargs)
        except (AppError, StarletteHTTPException):
            raise
        except Exception as e:
            endpoint_logger.error(f"Unexpected error: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=API_INTERNAL_ERROR_MESSAGE
            ) from e

    return endpoint_with_internal_error


class AppErrorRoute(APIRoute):
    """A route whose endpoint answers unexpected exceptions with a logged 500 (see module doc)."""

    def __init__(self, path: str, endpoint: Callable[..., Any], **kwargs: Any) -> None:
        super().__init__(path, _with_internal_error(endpoint), **kwargs)
