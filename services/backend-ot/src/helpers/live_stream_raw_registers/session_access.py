"""Which live stream sessions a caller may see and act on: those of the sites it can access.

A session belongs to the site its stream named (stored with its params). A session stored before
streams named a site has no owner and is treated as gone.
"""

from pydantic import ValidationError as PydanticValidationError

from constants.auth import AUTH_FORBIDDEN_SITE_MESSAGE
from helpers.live_stream_raw_registers.redis_history import LiveStreamHistoryStore
from schemas.api_models.live_stream_raw_registers import LiveStreamRawRegistersParams
from schemas.auth import Principal
from utils.exceptions import ForbiddenError


def parse_session_params(raw: dict | None) -> LiveStreamRawRegistersParams | None:
    """The stored params, or None if there are none or they predate site ownership."""
    if raw is None:
        return None
    try:
        return LiveStreamRawRegistersParams.model_validate(raw)
    except PydanticValidationError:
        return None


async def accessible_session_params(
    store: LiveStreamHistoryStore, session_id: str, principal: Principal
) -> LiveStreamRawRegistersParams | None:
    """The session's params (None if unknown or expired); 403 if its site isn't the caller's."""
    params = parse_session_params(await store.get_session_params(session_id))
    if params is not None and not principal.can_access_site(params.site_id):
        raise ForbiddenError(AUTH_FORBIDDEN_SITE_MESSAGE)
    return params


async def accessible_sessions(
    store: LiveStreamHistoryStore, principal: Principal
) -> list[tuple[str, LiveStreamRawRegistersParams]]:
    """Every stored session of the sites the caller can access."""
    sessions: list[tuple[str, LiveStreamRawRegistersParams]] = []
    for session_id, raw in await store.list_all_sessions():
        params = parse_session_params(raw)
        if params is not None and principal.can_access_site(params.site_id):
            sessions.append((session_id, params))
    return sessions
