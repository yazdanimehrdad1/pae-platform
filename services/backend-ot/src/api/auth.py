"""Authentication and authorization dependencies for the API.

- `get_principal`: the caller from `Authorization: Bearer <jwt>`, checked by the app's
  TokenVerifier (`app.state.token_verifier`, set in create_app). 401 when missing or invalid.
- `authorize(write_permission, read_permission=...)`: a router-level dependency. Safe methods need
  `read_permission`, the others `write_permission`; a `site_id` path or query parameter must be
  a site the principal can access (403 otherwise).
- `require_permission(permission)`: a per-route addition for routes stricter than their router.

Every /api route but /api/healthz, /api/readyz and /api/edge/* (the box's own token) depends on
`authorize` (tests/unit/api/test_auth_coverage.py walks the app to check it).
"""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from constants.auth import (
    AUTH_FORBIDDEN_PERMISSION_MESSAGE,
    AUTH_FORBIDDEN_SITE_MESSAGE,
    AUTH_MISSING_TOKEN_MESSAGE,
    AUTH_OPENAPI_SCHEME_NAME,
    AUTH_PERMISSION_READ,
    AUTH_SAFE_METHODS,
)
from schemas.auth import Principal
from services.auth.token_verifier import TokenVerifier
from utils.exceptions import AuthenticationError, ForbiddenError

_bearer = HTTPBearer(
    auto_error=False,
    scheme_name=AUTH_OPENAPI_SCHEME_NAME,
    description="A JWT from the identity provider (AUTH_ISSUER), audience backend-ot",
)


async def get_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    """The verified caller. Also kept on request.state for the audit log."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError(AUTH_MISSING_TOKEN_MESSAGE)
    verifier: TokenVerifier = request.app.state.token_verifier
    principal = await verifier.verify(credentials.credentials)
    request.state.principal = principal
    return principal


CurrentPrincipal = Annotated[Principal, Depends(get_principal)]


def _requested_site_id(request: Request) -> int | None:
    raw = request.path_params.get("site_id")
    if raw is None:
        raw = request.query_params.get("site_id")
    if raw is None:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None  # not a site id: the route's own validation answers 422


def require_site_access(principal: Principal, site_id: int) -> None:
    """403 unless the principal may see this site."""
    if not principal.can_access_site(site_id):
        raise ForbiddenError(AUTH_FORBIDDEN_SITE_MESSAGE)


def authorize(
    write_permission: str | None = None, *, read_permission: str = AUTH_PERMISSION_READ
) -> Callable[..., Awaitable[Principal]]:
    """A dependency enforcing the method's permission and the requested site (see module doc).
    write_permission None = the router has no unsafe methods (they are refused)."""

    async def check_access(request: Request, principal: CurrentPrincipal) -> Principal:
        permission = read_permission if request.method in AUTH_SAFE_METHODS else write_permission
        if permission is None or not principal.has_permission(permission):
            raise ForbiddenError(AUTH_FORBIDDEN_PERMISSION_MESSAGE, {"permission": permission})
        site_id = _requested_site_id(request)
        if site_id is not None:
            require_site_access(principal, site_id)
        return principal

    check_access.__name__ = f"authorize_{write_permission or 'read_only'}"
    return check_access


def require_permission(permission: str) -> Callable[..., Awaitable[Principal]]:
    """A per-route dependency: the principal must hold `permission` whatever the method."""

    async def check_permission(principal: CurrentPrincipal) -> Principal:
        if not principal.has_permission(permission):
            raise ForbiddenError(AUTH_FORBIDDEN_PERMISSION_MESSAGE, {"permission": permission})
        return principal

    check_permission.__name__ = f"require_{permission}"
    return check_permission
