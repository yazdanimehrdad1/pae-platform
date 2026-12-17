"""The audit log: who changed what through the API (recorded by api/middleware/audit.py), in the
standard audit shape shared with intelli-gateway (AuditEvent / AuditEventsPage)."""

from fastapi import APIRouter, Depends, Query

from api.auth import CurrentPrincipal, authorize
from api.error_handling import AppErrorRoute
from constants.audit import AUDIT_EVENTS_DEFAULT_LIMIT, AUDIT_EVENTS_MAX_LIMIT
from constants.auth import AUTH_PERMISSION_VIEW_AUDIT
from db.audit_events import list_audit_events
from schemas.api_models.audit_events import AuditEventsPage

router = APIRouter(
    prefix="/audit-events",
    tags=["audit-events"],
    route_class=AppErrorRoute,
    dependencies=[Depends(authorize(read_permission=AUTH_PERMISSION_VIEW_AUDIT))],
)


@router.get("", response_model=AuditEventsPage, summary="The audit log, newest first")
async def list_audit_events_endpoint(
    principal: CurrentPrincipal,
    site_id: int | None = Query(None, description="Only this site's events"),
    before: int | None = Query(None, ge=1, description="Only events older than this id (paging)"),
    limit: int = Query(AUDIT_EVENTS_DEFAULT_LIMIT, ge=1, le=AUDIT_EVENTS_MAX_LIMIT),
) -> AuditEventsPage:
    """Every change request that passed authentication. super_admin sees all of them; an admin
    only the events of the sites it can access (403 for another site's `site_id`); engineers
    and the service account none (403). Events are kept AUDIT_EVENTS_RETENTION_DAYS (30) days."""
    events = await list_audit_events(
        limit=limit,
        before=before,
        site_id=site_id,
        site_ids=None if principal.sees_all_sites else principal.site_ids,
    )
    next_before = events[-1].id if len(events) == limit else None
    return AuditEventsPage(events=events, next_before=next_before)
