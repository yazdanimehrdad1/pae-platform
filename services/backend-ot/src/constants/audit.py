"""The audit log of changes made through the API (table audit_events)."""

from typing import Final

# GET /api/audit-events: events per page when no limit is given.
AUDIT_EVENTS_DEFAULT_LIMIT = 100
# GET /api/audit-events: the largest page.
AUDIT_EVENTS_MAX_LIMIT = 500
# Header nginx sets to the client's address (the peer address is used without it).
AUDIT_CLIENT_IP_HEADER = "X-Real-IP"
# Longest stored client address / route template / subject (column sizes).
AUDIT_CLIENT_IP_MAX_LENGTH = 64
# The `source` of every audit event this service serves (the shape shared with intelli-gateway).
AUDIT_EVENTS_SOURCE = "backend-ot"
# An audit event's `action`, by the HTTP method of the recorded request.
AUDIT_ACTION_CREATE = "create"
AUDIT_ACTION_UPDATE = "update"
AUDIT_ACTION_DELETE = "delete"
AUDIT_ACTION_BY_METHOD: dict[str, str] = {
    "POST": AUDIT_ACTION_CREATE,
    "PUT": AUDIT_ACTION_UPDATE,
    "PATCH": AUDIT_ACTION_UPDATE,
    "DELETE": AUDIT_ACTION_DELETE,
}
# An audit event's `outcome`: status < 400 ok, 4xx refused, 5xx error.
AUDIT_OUTCOME_OK: Final = "ok"
AUDIT_OUTCOME_REFUSED: Final = "refused"
AUDIT_OUTCOME_ERROR: Final = "error"
# First status code that counts as refused (4xx), and as an error (5xx).
AUDIT_OUTCOME_REFUSED_MIN_STATUS = 400
AUDIT_OUTCOME_ERROR_MIN_STATUS = 500
# An audit event's `detail`, from the status code answered.
AUDIT_DETAIL_TEMPLATE = "HTTP {status_code}"
# How long audit events are kept; older ones are deleted by the audit_events_prune job.
AUDIT_EVENTS_RETENTION_DAYS = 30
# How often the audit_events_prune job runs (it also runs soon after the scheduler starts).
AUDIT_EVENTS_PRUNE_INTERVAL_HOURS = 24
