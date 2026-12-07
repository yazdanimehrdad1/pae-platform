"""Request ids: taken from X-Request-Id or generated, put in the logging context and echoed.

An unexpected error (a bug: anything the app's exception handlers don't map) is logged here with
its stack trace and answered as a JSON 500 carrying the request id, never its text."""

import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from intelli_gateway.utils.logger import request_id_var

logger = logging.getLogger(__name__)

INTERNAL_ERROR_MESSAGE = "Something went wrong on our side."

REQUEST_ID_HEADER = "X-Request-Id"


async def request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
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
