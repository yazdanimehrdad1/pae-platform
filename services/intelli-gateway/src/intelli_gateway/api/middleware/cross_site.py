"""Refuses a state-changing request (POST/PUT/PATCH/DELETE) that a browser sent from another
site (CSRF), on top of the session cookie's SameSite=Lax.

A browser marks where a request came from: `Sec-Fetch-Site` (every current browser) and `Origin`
(sent on every POST/PUT/PATCH/DELETE). A request is refused when Sec-Fetch-Site says it came from
another site, or, without Sec-Fetch-Site, when Origin names another host than the one the request
was sent to (`Host`; nginx forwards the browser's). A request with neither header did not come
from a browser page (curl, a script, another service) and goes on: it carries no browser cookie
an attacker could borrow. web-plusdas's nginx applies the same rule in front."""

from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from intelli_gateway.constants.auth import (
    AUTH_ALLOWED_FETCH_SITES,
    AUTH_CROSS_SITE_MESSAGE,
    AUTH_UNSAFE_METHODS,
)
from intelli_gateway.utils.logger import request_id_var


def _hostname(host_header: str) -> str:
    return (urlsplit(f"//{host_header}").hostname or "").lower()


def is_cross_site(method: str, headers: dict[str, str]) -> bool:
    if method.upper() not in AUTH_UNSAFE_METHODS:
        return False
    fetch_site = headers.get("sec-fetch-site")
    if fetch_site is not None:
        return fetch_site.lower() not in AUTH_ALLOWED_FETCH_SITES
    origin = headers.get("origin")
    if origin is None:
        return False
    origin_host = (urlsplit(origin).hostname or "").lower()
    return not origin_host or origin_host != _hostname(headers.get("host", ""))


async def cross_site_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    if is_cross_site(request.method, dict(request.headers)):
        return JSONResponse(
            status_code=403,
            content={
                "detail": AUTH_CROSS_SITE_MESSAGE,
                "request_id": request_id_var.get() or "-",
                "code": "cross_site",
            },
        )
    return await call_next(request)
