"""FastAPI dependencies: who is asking (the session cookie), access checks, the wired services."""

from datetime import timedelta
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.agent.service import GatewayService
from intelli_gateway.auth.service import MFA_SETUP_REQUIRED, Authenticated, AuthService
from intelli_gateway.config import Settings
from intelli_gateway.constants.auth import AUTH_CLIENT_IP_HEADER
from intelli_gateway.interfaces.identity_provider import IdentityProvider
from intelli_gateway.interfaces.site_data import SiteDataConnector
from intelli_gateway.knowledge.service import SiteKnowledgeService
from intelli_gateway.load_forecast.service import LoadForecastService
from intelli_gateway.schemas.context import RequestContext
from intelli_gateway.schemas.users import User
from intelli_gateway.site_profile.service import SiteProfileService
from intelli_gateway.solar_forecast.service import ForecastService
from intelli_gateway.utility_rates.service import UtilityRateService
from intelli_gateway.utils.exceptions import (
    ForbiddenError,
    MfaSetupRequiredError,
    UnauthorizedError,
)
from intelli_gateway.utils.logger import request_id_var

DEV_USER_ID = "dev-user"
# The session cookie's name. Fixed: web-plusdas's nginx reads it by this name for its login check.
SESSION_COOKIE = "plusdas_session"


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_auth_service(request: Request) -> AuthService:
    service: AuthService = request.app.state.services.auth
    return service


def get_client_ip(request: Request) -> str:
    """The client's address for the login limits: nginx's X-Real-IP (it overwrites whatever a
    client sends), else the TCP peer (the service reached directly, local only)."""
    forwarded = request.headers.get(AUTH_CLIENT_IP_HEADER, "").strip()
    if forwarded:
        return forwarded
    return request.client.host if request.client else ""


def set_session_cookie(
    response: Response, settings: Settings, token: str, max_age: timedelta
) -> None:
    """HttpOnly (scripts never see the token), SameSite=Lax, path / (nginx's auth check on the
    other services' routes reads it too), Secure once the site is on HTTPS."""
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(max_age.total_seconds()),
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
    )


async def get_session_for_setup(request: Request, response: Response) -> Authenticated:
    """The session of the cookie, even while its account still has to set up its second factor
    (the routes that set it up, /me, logout). 401 without a valid session. Re-issues the cookie
    when the request slid the session's expiry forward. Never falls back to the dev headers:
    per-user routes always need a real login."""
    settings = get_settings(request)
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise UnauthorizedError("not logged in")
    authenticated = await get_auth_service(request).authenticate(token)
    if authenticated.renewed_until is not None and authenticated.ends_at is not None:
        remaining = authenticated.ends_at - get_auth_service(request).now()
        set_session_cookie(response, settings, token, remaining)
    return authenticated


async def get_authenticated(
    authenticated: Annotated[Authenticated, Depends(get_session_for_setup)],
) -> Authenticated:
    """The session of the cookie; 401 without one, 403 (code mfa_setup_required) while its
    account still has to set up its second factor."""
    if authenticated.user.must_enroll_mfa():
        raise MfaSetupRequiredError(MFA_SETUP_REQUIRED)
    return authenticated


async def get_current_user(
    authenticated: Annotated[Authenticated, Depends(get_authenticated)],
) -> User:
    """The logged-in user (see get_authenticated)."""
    return authenticated.user


def get_identity(request: Request) -> IdentityProvider:
    identity: IdentityProvider = request.app.state.services.identity
    return identity


async def require_admin(request: Request, user: Annotated[User, Depends(get_current_user)]) -> User:
    """A logged-in site admin or super admin (session only, never the dev headers), with access
    to the route's site when it has a `site_id`; 401/403 otherwise."""
    if user.role not in ("site_admin", "super_admin"):
        raise ForbiddenError("requires the site admin role")
    site_id = request.path_params.get("site_id")
    if site_id is not None and not user.can_access_site(int(site_id)):
        raise ForbiddenError("no access to this site")
    return user


async def require_super_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    """The logged-in super admin (accounts, roles, site grants, the auth event log)."""
    if user.role != "super_admin":
        raise ForbiddenError("requires the super admin role")
    return user


def _split(header: str | None) -> list[str]:
    return [part.strip() for part in (header or "").split(",") if part.strip()]


async def get_request_context(
    request: Request,
    response: Response,
    x_user_id: str | None = Header(default=None, description="Dev auth only: user id."),
    x_roles: str | None = Header(default=None, description="Dev auth only: comma-separated roles."),
    x_site_ids: str | None = Header(
        default=None, description="Dev auth only: comma-separated site ids the user may access."
    ),
) -> RequestContext:
    """Who is asking: the logged-in user. With AUTH_DEV_HEADERS on, a request without a session
    cookie is taken from the X-* headers instead (or the dev user). Tools and the agent loop only
    see RequestContext."""
    settings = get_settings(request)
    if request.cookies.get(SESSION_COOKIE) or not settings.auth_dev_headers:
        user = (await get_authenticated(await get_session_for_setup(request, response))).user
        return RequestContext(
            user_id=str(user.id),
            roles=frozenset({user.role}),
            site_ids=None if user.sees_all_sites() else frozenset(user.site_ids),
            request_id=request_id_var.get() or "-",
        )
    site_ids: frozenset[int] | None = None
    if x_site_ids is not None:
        try:
            site_ids = frozenset(int(part) for part in _split(x_site_ids))
        except ValueError as error:
            raise HTTPException(
                status_code=400, detail="X-Site-Ids must be comma-separated integers"
            ) from error
    return RequestContext(
        user_id=x_user_id or DEV_USER_ID,
        roles=frozenset(_split(x_roles) or ["engineer"]),
        site_ids=site_ids,
        request_id=request_id_var.get() or "-",
    )


def get_service(request: Request) -> GatewayService:
    service: GatewayService = request.app.state.services.gateway
    return service


def get_forecast_service(request: Request) -> ForecastService:
    service: ForecastService = request.app.state.services.forecast
    return service


def get_load_forecast_service(request: Request) -> LoadForecastService:
    service: LoadForecastService = request.app.state.services.load_forecast
    return service


def get_site_profile_service(request: Request) -> SiteProfileService:
    service: SiteProfileService = request.app.state.services.site_profiles
    return service


def get_knowledge_service(request: Request) -> SiteKnowledgeService:
    service: SiteKnowledgeService = request.app.state.services.knowledge
    return service


def get_database(request: Request) -> AsyncEngine:
    """This service's own Postgres engine. DATABASE_URL is required, so it is always set at
    runtime; only test services (tests/doubles/) leave it unset."""
    database: AsyncEngine | None = request.app.state.services.database
    if database is None:
        raise RuntimeError("no database engine: these services were built without one")
    return database


def require_site_access(ctx: RequestContext, site_id: int) -> None:
    if not ctx.can_access_site(site_id):
        raise ForbiddenError("no access to this site")


def require_site_admin(ctx: RequestContext, site_id: int | None) -> None:
    """Configuring one site needs a site admin with access to it (or a super admin); every site at
    once needs a super admin."""
    if site_id is None:
        if not ctx.is_super_admin:
            raise ForbiddenError("requires the super admin role")
    elif not ctx.can_administer_site(site_id):
        raise ForbiddenError("requires the site admin role on this site")


def get_site_data(request: Request) -> SiteDataConnector:
    """The gated connector (approved sites, devices, points and site functions only)."""
    site_data: SiteDataConnector = request.app.state.services.site_data
    return site_data


def get_utility_rate_service(request: Request) -> UtilityRateService:
    service: UtilityRateService = request.app.state.services.utility_rates
    return service
