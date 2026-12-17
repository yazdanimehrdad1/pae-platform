"""Login, logout, the logged-in user and nginx's login check. The session token travels only in
the HttpOnly cookie."""

from fastapi import APIRouter, Depends, Request, Response, status

from intelli_gateway.api.dependencies import (
    SESSION_COOKIE,
    clear_session_cookie,
    get_auth_service,
    get_authenticated,
    get_client_ip,
    get_identity,
    get_session_for_setup,
    get_settings,
    set_session_cookie,
)
from intelli_gateway.auth.service import Authenticated, AuthService
from intelli_gateway.config import Settings
from intelli_gateway.constants.auth import AUTH_ROLE_RESPONSE_HEADER, AUTH_TOKEN_RESPONSE_HEADER
from intelli_gateway.interfaces.identity_provider import IdentityProvider
from intelli_gateway.schemas.api_models.requests import LoginRequest, PasswordChangeRequest
from intelli_gateway.schemas.api_models.responses import ErrorResponse, MeResponse
from intelli_gateway.schemas.users import User

router = APIRouter(prefix="/v1", tags=["auth"])


def me_response(user: User) -> MeResponse:
    return MeResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        all_sites=user.sees_all_sites(),
        site_ids=list(user.site_ids),
        mfa_enabled=user.mfa_enabled,
        mfa_setup_required=user.must_enroll_mfa(),
    )


@router.post(
    "/auth/login",
    response_model=MeResponse,
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Wrong email or password, or a wrong code; code `mfa_required`: "
            "the password was right, send it again with the authenticator code",
        },
        429: {
            "model": ErrorResponse,
            "description": "Too many attempts for this account or from this address "
            "(Retry-After says when to try again)",
        },
    },
    summary="Log in: sets the session cookie",
)
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    client_ip: str = Depends(get_client_ip),
    settings: Settings = Depends(get_settings),
    auth: AuthService = Depends(get_auth_service),
) -> MeResponse:
    user, token = await auth.login(
        body.email,
        body.password,
        client_ip,
        code=body.code,
        user_agent=request.headers.get("user-agent", ""),
    )
    set_session_cookie(response, settings, token, auth.session_max_lifetime)
    return me_response(user)


@router.post(
    "/auth/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Log out: ends the session and clears the cookie",
)
async def logout(
    request: Request,
    client_ip: str = Depends(get_client_ip),
    settings: Settings = Depends(get_settings),
    auth: AuthService = Depends(get_auth_service),
) -> Response:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        await auth.logout(token, client_ip)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookie(response, settings)
    return response


@router.get(
    "/me",
    response_model=MeResponse,
    responses={401: {"model": ErrorResponse, "description": "Not logged in"}},
    summary="The logged-in user (also while two-factor sign-in still has to be set up)",
)
async def me(authenticated: Authenticated = Depends(get_session_for_setup)) -> MeResponse:
    return me_response(authenticated.user)


@router.get(
    "/auth/introspect",
    response_model=MeResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Not logged in"},
        403: {"model": ErrorResponse, "description": "Two-factor sign-in must be set up first"},
    },
    summary="nginx's login check: the session's access token, in the X-Auth-Token header",
)
async def introspect(
    response: Response,
    authenticated: Authenticated = Depends(get_authenticated),
    auth: AuthService = Depends(get_auth_service),
    identity: IdentityProvider = Depends(get_identity),
) -> MeResponse:
    """For web-plusdas's nginx only (its auth_request; nginx serves this path to nobody else):
    turns the session cookie into a short-lived signed JWT (header X-Auth-Token) that nginx
    forwards to backend-ot as `Authorization: Bearer`, and the role (X-Auth-Role)."""
    subject = await auth.token_subject(authenticated)
    response.headers[AUTH_TOKEN_RESPONSE_HEADER] = identity.access_token(subject)
    response.headers[AUTH_ROLE_RESPONSE_HEADER] = authenticated.user.role
    response.headers["Cache-Control"] = "no-store"
    return me_response(authenticated.user)


@router.put(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        401: {"model": ErrorResponse, "description": "Not logged in"},
        403: {"model": ErrorResponse, "description": "The current password is wrong"},
    },
    summary="Change your own password (your other sessions end; this one stays)",
)
async def change_password(
    body: PasswordChangeRequest,
    request: Request,
    client_ip: str = Depends(get_client_ip),
    authenticated: Authenticated = Depends(get_session_for_setup),
    auth: AuthService = Depends(get_auth_service),
) -> Response:
    token = request.cookies.get(SESSION_COOKIE, "")
    await auth.change_own_password(
        authenticated.user.id, token, body.current_password, body.new_password, client_ip
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
