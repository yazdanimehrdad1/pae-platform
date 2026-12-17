"""Maps a stored audit_events row to the standard AuditEvent shape shared with intelli-gateway
(pure: no I/O)."""

from constants.audit import (
    AUDIT_ACTION_BY_METHOD,
    AUDIT_DETAIL_TEMPLATE,
    AUDIT_EVENTS_SOURCE,
    AUDIT_OUTCOME_ERROR,
    AUDIT_OUTCOME_ERROR_MIN_STATUS,
    AUDIT_OUTCOME_OK,
    AUDIT_OUTCOME_REFUSED,
    AUDIT_OUTCOME_REFUSED_MIN_STATUS,
)
from schemas.api_models.audit_events import AuditEvent, AuditEventStored, AuditOutcome


def audit_action(method: str) -> str:
    """create (POST), update (PUT/PATCH), delete (DELETE). Only those methods are recorded; any
    other is served lower-cased rather than guessed."""
    normalized = method.upper()
    return AUDIT_ACTION_BY_METHOD.get(normalized, normalized.lower())


def audit_outcome(status_code: int) -> AuditOutcome:
    """ok below 400, refused for 4xx, error for 5xx."""
    if status_code >= AUDIT_OUTCOME_ERROR_MIN_STATUS:
        return AUDIT_OUTCOME_ERROR
    if status_code >= AUDIT_OUTCOME_REFUSED_MIN_STATUS:
        return AUDIT_OUTCOME_REFUSED
    return AUDIT_OUTCOME_OK


def audit_detail(status_code: int) -> str:
    return AUDIT_DETAIL_TEMPLATE.format(status_code=status_code)


def to_audit_event(stored: AuditEventStored) -> AuditEvent:
    return AuditEvent(
        id=stored.id,
        occurred_at=stored.occurred_at,
        source=AUDIT_EVENTS_SOURCE,
        actor=stored.subject,
        actor_roles=list(stored.roles),
        action=audit_action(stored.method),
        target=stored.route,
        target_params=dict(stored.path_params),
        site_id=stored.site_id,
        outcome=audit_outcome(stored.status_code),
        detail=audit_detail(stored.status_code),
        client_ip=stored.client_ip,
    )
