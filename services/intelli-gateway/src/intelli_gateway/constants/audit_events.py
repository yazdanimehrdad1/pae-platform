"""Audit event constants: the auth event log served in the standard AuditEvent shape (shared
with backend-ot), and how long it is kept."""

# The `source` of every audit event this service serves (backend-ot serves its own name).
AUDIT_EVENTS_SOURCE = "intelli-gateway"
# Days an auth event is kept; older ones are deleted by the prune job.
AUDIT_EVENTS_RETENTION_DAYS = 30
# Minutes between runs of the prune job (daily; it also runs at startup).
AUDIT_EVENTS_PRUNE_INTERVAL_MINUTES = 24 * 60
# Auth actions served with outcome "refused" (every other action is "ok").
AUDIT_EVENTS_REFUSED_ACTIONS = frozenset({"login_failed", "login_refused"})
# The `target` of an event about a user account ("" when there is no target user).
AUDIT_EVENTS_USER_TARGET = "user"
