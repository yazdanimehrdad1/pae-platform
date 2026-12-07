"""Request ids: taken from X-Request-Id or generated, put in the logging context and echoed.

An incoming id is kept only if it is short and plain (letters, digits, '-'), so a caller can't
put arbitrary text into the logs, the response header or an error body; otherwise a new one is
generated.

An unexpected error (a bug: anything the app's exception handlers don't map) is logged here with
its stack trace and answered as a JSON 500 carrying the request id, never its text."""

import logging
import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from intelli_gateway.utils.logger import request_id_var

logger = logging.getLogger(__name__)

INTERNAL_ERROR_MESSAGE = "Something went wrong on our side."

REQUEST_ID_HEADER = "X-Request-Id"

VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9-]{1,64}")


def resolve_request_id(incoming: str | None) -> str:
    """The caller's id if it is valid, otherwise a new one."""
    if incoming is not None and VALID_REQUEST_ID.fullmatch(incoming):
        return incoming
    return uuid.uuid4().hex


async def request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = resolve_request_id(request.headers.get(REQUEST_ID_HEADER))
    token = request_id_var.set(request_id)
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled_error", extra={"fields": {"path": request.url.path}})
        response = JSONResponse(
            status_code=500,
            content={"detail": INTERNAL_ERROR_MESSAGE, "request_id": request_id},
        )
    finally:
        request_id_var.reset(token)
    response.headers[REQUEST_ID_HEADER] = request_id
    return response
