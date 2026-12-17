"""Audit log middleware: records every change request (POST/PUT/PATCH/DELETE) that passed
authentication, whatever its outcome (4xx/5xx included), in audit_events.

Recorded: who (sub, roles), the method, the route template and its path parameters, the site, the
status code and the client address. Never the request body, the query string or the token.
A request that failed authentication (401) has no principal and isn't recorded; nor are the edge
box's calls (its own token, no principal). A handler that knows the site from somewhere else
than the path (a body, a stored session) sets request.state.audit_site_id.

Events are kept 30 days (AUDIT_EVENTS_RETENTION_DAYS), pruned daily by the audit_events_prune job.
GET /api/audit-events serves them in the standard audit shape shared with intelli-gateway
(AuditEvent, mapped by helpers/audit/events.py).
"""

from collections.abc import Awaitable, Callable

from fastapi import Request, Response, status

from api.client_address import client_ip
from constants.auth import AUTH_SAFE_METHODS
from db.audit_events import insert_audit_event
from logger import get_logger
from schemas.api_models.audit_events import AuditEventCreate
from schemas.auth import Principal

logger = get_logger(__name__)


def _route_template(request: Request) -> str:
    """The matched route's full path template. FastAPI keeps the route as its router declared it
    (without the include prefix) in scope["route"], and the effective one, prefix included, under
    scope["fastapi"]; the raw path is the last resort."""
    fastapi_scope = request.scope.get("fastapi")
    effective_route = (
        fastapi_scope.get("effective_route_context") if isinstance(fastapi_scope, dict) else None
    )
    for candidate in (effective_route, request.scope.get("route")):
        template = getattr(candidate, "path", None)
        if isinstance(template, str) and template.startswith("/api/"):
            return template
    return request.url.path


def _site_id(request: Request, path_params: dict[str, str]) -> int | None:
    explicit = getattr(request.state, "audit_site_id", None)
    if isinstance(explicit, int):
        return explicit
    raw = path_params.get("site_id") or request.query_params.get("site_id")
    try:
        return int(raw) if raw is not None else None
    except ValueError:
        return None


async def _record(request: Request, status_code: int) -> None:
    principal = getattr(request.state, "principal", None)
    if not isinstance(principal, Principal):
        return
    path_params = {name: str(value) for name, value in request.path_params.items()}
    event = AuditEventCreate(
        subject=principal.subject,
        roles=sorted(principal.roles),
        method=request.method,
        route=_route_template(request),
        path_params=path_params,
        site_id=_site_id(request, path_params),
        status_code=status_code,
        client_ip=client_ip(request),
    )
    try:
        await insert_audit_event(event)
    except Exception as err:  # the change is done; a lost audit row must not turn it into a 500
        logger.error(
            f"audit_event_not_recorded {event.method} {event.route} {event.status_code}: {err}",
            exc_info=True,
        )


async def record_audit_event(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    if request.method in AUTH_SAFE_METHODS:
        return await call_next(request)
    try:
        response = await call_next(request)
    except Exception:
        await _record(request, status.HTTP_500_INTERNAL_SERVER_ERROR)
        raise
    await _record(request, response.status_code)
    return response
