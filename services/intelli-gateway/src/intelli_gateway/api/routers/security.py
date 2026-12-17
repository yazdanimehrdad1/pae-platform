"""Your sign-in security: two-factor sign-in (TOTP) and your logged-in browsers; and, for super
admins, the auth event log (logins, logouts, account changes) in the standard AuditEvent shape
shared with backend-ot."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status

from intelli_gateway.api.dependencies import (
    SESSION_COOKIE,
    get_auth_service,
    get_authenticated,
    get_client_ip,
    get_session_for_setup,
    require_super_admin,
)
from intelli_gateway.api.routers.auth import me_response
from intelli_gateway.auth.service import Authenticated, AuthService, hash_token, session_id
from intelli_gateway.constants.audit_events import (
    AUDIT_EVENTS_REFUSED_ACTIONS,
    AUDIT_EVENTS_SOURCE,
    AUDIT_EVENTS_USER_TARGET,
)
from intelli_gateway.schemas.api_models.requests import TotpCodeRequest
from intelli_gateway.schemas.api_models.responses import (
    AuditEvent,
    AuditEventsPage,
    ErrorResponse,
    MeResponse,
    SessionResponse,
    SessionsEndedResponse,
    TotpSetupResponse,
)
from intelli_gateway.schemas.users import StoredAuthEvent, User

router = APIRouter(
    prefix="/v1",
    tags=["security"],
    responses={401: {"model": ErrorResponse, "description": "Not logged in"}},
)
Auth = Annotated[AuthService, Depends(get_auth_service)]
ClientIp = Annotated[str, Depends(get_client_ip)]
# Setting up the second factor must work before it is set up.
SetupSession = Annotated[Authenticated, Depends(get_session_for_setup)]
Session = Annotated[Authenticated, Depends(get_authenticated)]


@router.post(
    "/me/mfa/setup",
    response_model=TotpSetupResponse,
    responses={409: {"model": ErrorResponse, "description": "Already set up"}},
    summary="Start setting up two-factor sign-in: a new secret for your authenticator app",
)
async def start_mfa_setup(session: SetupSession, auth: Auth) -> TotpSetupResponse:
    setup = await auth.start_totp(session.user.id)
    return TotpSetupResponse(secret=setup.secret, uri=setup.uri)


@router.post(
    "/me/mfa/confirm",
    response_model=MeResponse,
    responses={422: {"model": ErrorResponse, "description": "Wrong code, or no setup started"}},
    summary="Finish setting up two-factor sign-in with a code from the app",
)
async def confirm_mfa_setup(
    body: TotpCodeRequest, session: SetupSession, auth: Auth, client_ip: ClientIp
) -> MeResponse:
    await auth.confirm_totp(session.user.id, body.code, client_ip)
    return me_response(await auth.get_user(session.user.id))


@router.post(
    "/me/mfa/disable",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={403: {"model": ErrorResponse, "description": "Your role requires it"}},
    summary="Turn two-factor sign-in off (engineers only; needs a current code)",
)
async def disable_mfa(
    body: TotpCodeRequest, session: Session, auth: Auth, client_ip: ClientIp
) -> Response:
    await auth.disable_own_totp(session.user.id, body.code, client_ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me/sessions",
    response_model=list[SessionResponse],
    summary="Your logged-in browsers, most recently used first",
)
async def list_sessions(
    request: Request, session: SetupSession, auth: Auth
) -> list[SessionResponse]:
    return [
        SessionResponse(
            session_id=session_id(stored.token_hash),
            created_at=stored.created_at,
            last_seen_at=stored.last_seen_at,
            expires_at=stored.expires_at,
            user_agent=stored.user_agent,
            client_ip=stored.client_ip,
            current=stored.token_hash == hash_token(request.cookies.get(SESSION_COOKIE, "")),
        )
        for stored in await auth.list_sessions(session.user.id)
    ]


@router.delete(
    "/me/sessions",
    response_model=SessionsEndedResponse,
    summary="Log out everywhere else (every session but this one)",
)
async def end_other_sessions(
    request: Request, session: SetupSession, auth: Auth, client_ip: ClientIp
) -> SessionsEndedResponse:
    ended = await auth.end_sessions(
        session.user.id, keep_token=request.cookies.get(SESSION_COOKIE, ""), client_ip=client_ip
    )
    return SessionsEndedResponse(ended=ended)


@router.delete(
    "/me/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={404: {"model": ErrorResponse, "description": "Not one of your sessions"}},
    summary="Log one of your browsers out",
)
async def end_session(
    session_id: str, session: SetupSession, auth: Auth, client_ip: ClientIp
) -> Response:
    await auth.end_sessions(session.user.id, only_session_id=session_id, client_ip=client_ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/audit-events",
    response_model=AuditEventsPage,
    responses={403: {"model": ErrorResponse, "description": "Not a super admin"}},
    summary="Logins, logouts and account changes, newest first (super admins)",
)
async def list_audit_events(
    super_admin: Annotated[User, Depends(require_super_admin)],
    auth: Auth,
    before: int | None = Query(None, description="Only events older than this id (paging)."),
    limit: int = Query(100, ge=1, le=500),
) -> AuditEventsPage:
    del super_admin
    events = await auth.list_events(before, limit)
    return AuditEventsPage(
        events=[audit_event(event) for event in events],
        next_before=events[-1].id if len(events) == limit else None,
    )


def audit_event(event: StoredAuthEvent) -> AuditEvent:
    """An auth event in the standard AuditEvent shape (the same as backend-ot's)."""
    has_target = event.target_user_id is not None
    return AuditEvent(
        id=event.id,
        occurred_at=event.occurred_at,
        source=AUDIT_EVENTS_SOURCE,
        actor=str(event.actor_user_id) if event.actor_user_id is not None else None,
        actor_roles=[event.actor_role] if event.actor_role is not None else [],
        action=event.action,
        target=AUDIT_EVENTS_USER_TARGET if has_target else "",
        target_params={"user_id": str(event.target_user_id)} if has_target else {},
        site_id=None,
        outcome="refused" if event.action in AUDIT_EVENTS_REFUSED_ACTIONS else "ok",
        detail=event.detail,
        client_ip=event.client_ip or None,
    )
