"""The audit log of changes made through the API (GET /api/audit-events).

`AuditEvent` / `AuditEventsPage` are the standard audit shape shared with intelli-gateway: the
same field names, types and order in both services. `AuditEventCreate` / `AuditEventStored` are
this service's own rows (table audit_events), mapped to the standard shape by helpers/audit.
"""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

AuditOutcome = Literal["ok", "refused", "error"]


class AuditEventCreate(BaseModel):
    """One authenticated change request, as the audit middleware records it (internal)."""

    subject: str
    roles: list[str]
    method: str
    route: str
    path_params: dict[str, str]
    site_id: int | None
    status_code: int
    client_ip: str | None


class AuditEventStored(AuditEventCreate):
    """A stored audit_events row (internal; the API serves it as an AuditEvent)."""

    id: int
    occurred_at: datetime


class AuditEvent(BaseModel):
    """One change made through the API: the standard audit shape shared with intelli-gateway.
    Request bodies and tokens are never recorded."""

    id: int = Field(
        ..., description="Increasing per service; pass the last one as `before` for the next page"
    )
    occurred_at: AwareDatetime = Field(..., description="When the request was answered")
    source: str = Field(..., description="The service that recorded the event, e.g. backend-ot")
    actor: str | None = Field(
        ...,
        description="The token's sub of who did it (a user id, or a service account); "
        "null when nobody was logged in",
    )
    actor_roles: list[str] = Field(
        ..., description="The caller's roles at the time; empty when unknown"
    )
    action: str = Field(..., description="create (POST), update (PUT/PATCH) or delete (DELETE)")
    target: str = Field(
        ...,
        description="The route template, e.g. /api/devices/site/{site_id}/devices/{device_id}",
    )
    target_params: dict[str, str] = Field(..., description="The route's path parameters")
    site_id: int | None = Field(..., description="The site the request was about; null when none")
    outcome: AuditOutcome = Field(
        ..., description="ok (status < 400), refused (4xx) or error (5xx)"
    )
    detail: str = Field(..., description="The HTTP status answered, e.g. HTTP 404")
    client_ip: str | None = Field(..., description="X-Real-IP (nginx), else the peer address")


class AuditEventsPage(BaseModel):
    """Newest first. `next_before` is set while older events may follow."""

    events: list[AuditEvent] = Field(..., description="The events of this page, newest first")
    next_before: int | None = Field(
        ..., description="Pass as `before` for the next, older page; null on the last page"
    )
