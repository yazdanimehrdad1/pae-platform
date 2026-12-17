"""Authentication and authorization of the API (api/auth.py).

Invariants guarded:
- Every /api route depends on `authorize` except exactly GET /api/healthz, GET /api/readyz and the
  edge box's /api/edge/* (the test walks app.routes, so a new router without it fails here), and
  each of them answers 401 + WWW-Authenticate: Bearer without a token or with a bad one, before
  touching anything.
- The OpenAPI spec declares the bearerAuth scheme on every protected operation and on no exempt one.
- The policy: safe methods need `read`, others the router's permission; a site_id (path or
  query) the principal can't access is 403; per role (super_admin, admin, engineer, service).
"""

import re
from collections.abc import Iterator

import httpx
import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from api.auth import authorize, require_permission
from api.error_handling import app_error_handler
from app import create_app
from constants.auth import (
    AUTH_OPENAPI_SCHEME_NAME,
    AUTH_PERMISSION_CONFIGURE_SITE,
    AUTH_PERMISSION_EDIT_ALARMS,
    AUTH_PERMISSION_MANAGE_SITES,
    AUTH_ROLE_ENGINEER,
    AUTH_ROLE_SERVICE,
    AUTH_ROLE_SITE_ADMIN,
    AUTH_ROLE_SUPER_ADMIN,
)
from schemas.auth import Principal
from schemas.tests_models import ApiErrorResponse
from unit.auth_tokens import FakeIssuer, bearer, mint_token, role_headers
from utils.exceptions import AppError

EXEMPT_OPERATIONS = {("GET", "/api/healthz"), ("GET", "/api/readyz")}
EDGE_PREFIX = "/api/edge/"
GRANTED_SITE = 1001
OTHER_SITE = 2002


def _walk(routes: list, prefix: str) -> Iterator[tuple[str, APIRoute]]:
    for route in routes:
        if isinstance(route, APIRoute):
            yield prefix + route.path, route
        elif hasattr(route, "original_router"):  # FastAPI's included router
            yield from _walk(route.original_router.routes, prefix + route.include_context.prefix)


def api_operations(app: FastAPI) -> list[tuple[str, str, APIRoute]]:
    return sorted(
        (method, path, route)
        for path, route in _walk(app.routes, "")
        for method in route.methods
        if path.startswith("/api/")
    )


def _dependency_names(dependant: Dependant) -> set[str]:
    names = {getattr(dependant.call, "__name__", "")}
    for child in dependant.dependencies:
        names |= _dependency_names(child)
    return names


def _is_exempt(method: str, path: str) -> bool:
    return (method, path) in EXEMPT_OPERATIONS or path.startswith(EDGE_PREFIX)


def _concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", str(GRANTED_SITE), path)


APP = create_app(token_verifier=FakeIssuer().verifier())
OPERATIONS = api_operations(APP)
PROTECTED = [(method, path) for method, path, _ in OPERATIONS if not _is_exempt(method, path)]


class TestEveryRouteRequiresAuth:
    def test_the_walk_finds_the_routes(self):
        paths = {path for _, path, _ in OPERATIONS}
        assert {"/api/healthz", "/api/sites", "/api/edge/poll-plan", "/api/audit-events"} <= paths
        assert len(PROTECTED) > 100

    def test_only_the_exemptions_lack_the_authorize_dependency(self):
        unprotected = {
            (method, path)
            for method, path, route in OPERATIONS
            if not any(name.startswith("authorize_") for name in _dependency_names(route.dependant))
        }
        edge = {(method, path) for method, path in unprotected if path.startswith(EDGE_PREFIX)}
        assert edge, "the edge routes are expected to stay on the box's token"
        assert unprotected - edge == EXEMPT_OPERATIONS

    @pytest.mark.parametrize(("method", "path"), PROTECTED, ids=[f"{m} {p}" for m, p in PROTECTED])
    async def test_no_token_and_a_bad_token_are_401(self, method, path):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=APP), base_url="http://test"
        ) as client:
            for headers in ({}, bearer("garbage"), {"Authorization": "Basic dXNlcjpwYXNz"}):
                response = await client.request(method, _concrete(path), headers=headers)
                assert response.status_code == 401, (headers, response.text)
                assert response.headers["www-authenticate"] == "Bearer"
                ApiErrorResponse.model_validate(response.json())

    async def test_healthz_needs_no_token(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=APP), base_url="http://test"
        ) as client:
            assert (await client.get("/api/healthz")).status_code == 200

    def test_openapi_declares_bearer_auth_on_every_protected_operation(self):
        spec = APP.openapi()
        assert spec["components"]["securitySchemes"][AUTH_OPENAPI_SCHEME_NAME] == {
            "type": "http",
            "scheme": "bearer",
            "description": spec["components"]["securitySchemes"][AUTH_OPENAPI_SCHEME_NAME][
                "description"
            ],
        }
        for path, operations in spec["paths"].items():
            for method, operation in operations.items():
                schemes = {name for entry in operation.get("security", []) for name in entry}
                if _is_exempt(method.upper(), path):
                    assert AUTH_OPENAPI_SCHEME_NAME not in schemes, (method, path)
                else:
                    assert AUTH_OPENAPI_SCHEME_NAME in schemes, (method, path)


def _policy_app() -> FastAPI:
    """Two routers like the real ones: alarms-like (edit_alarms) and sites-like (configure_site,
    manage_sites on create)."""
    alarms = APIRouter(dependencies=[Depends(authorize(AUTH_PERMISSION_EDIT_ALARMS))])
    sites = APIRouter(dependencies=[Depends(authorize(AUTH_PERMISSION_CONFIGURE_SITE))])
    read_only = APIRouter(dependencies=[Depends(authorize())])

    @alarms.get("/alarms/site/{site_id}")
    @alarms.post("/alarms/site/{site_id}")
    async def alarm_route(site_id: int) -> int:
        return site_id

    @sites.put("/sites/{site_id}")
    async def update_site(site_id: int) -> int:
        return site_id

    @sites.post("/sites", dependencies=[Depends(require_permission(AUTH_PERMISSION_MANAGE_SITES))])
    async def create_site() -> int:
        return 0

    @read_only.get("/readings")
    @read_only.post("/readings")
    async def readings(site_id: int) -> int:
        return site_id

    app = FastAPI()
    app.state.token_verifier = FakeIssuer().verifier()
    app.add_exception_handler(AppError, app_error_handler)
    for router in (alarms, sites, read_only):
        app.include_router(router)
    return app


POLICY_APP = _policy_app()
ROLES = [AUTH_ROLE_SUPER_ADMIN, AUTH_ROLE_SITE_ADMIN, AUTH_ROLE_ENGINEER, AUTH_ROLE_SERVICE]
# (role, method, path template, expected status on the granted site)
EXPECTED: list[tuple[str, str, str, int]] = [
    (AUTH_ROLE_SUPER_ADMIN, "GET", "/alarms/site/{site}", 200),
    (AUTH_ROLE_SUPER_ADMIN, "POST", "/alarms/site/{site}", 200),
    (AUTH_ROLE_SUPER_ADMIN, "PUT", "/sites/{site}", 200),
    (AUTH_ROLE_SUPER_ADMIN, "POST", "/sites", 200),
    (AUTH_ROLE_SUPER_ADMIN, "GET", "/readings?site_id={site}", 200),
    (AUTH_ROLE_SUPER_ADMIN, "POST", "/readings?site_id={site}", 403),
    (AUTH_ROLE_SITE_ADMIN, "GET", "/alarms/site/{site}", 200),
    (AUTH_ROLE_SITE_ADMIN, "POST", "/alarms/site/{site}", 200),
    (AUTH_ROLE_SITE_ADMIN, "PUT", "/sites/{site}", 200),
    (AUTH_ROLE_SITE_ADMIN, "POST", "/sites", 403),
    (AUTH_ROLE_SITE_ADMIN, "GET", "/readings?site_id={site}", 200),
    (AUTH_ROLE_ENGINEER, "GET", "/alarms/site/{site}", 200),
    (AUTH_ROLE_ENGINEER, "POST", "/alarms/site/{site}", 200),
    (AUTH_ROLE_ENGINEER, "PUT", "/sites/{site}", 403),
    (AUTH_ROLE_ENGINEER, "POST", "/sites", 403),
    (AUTH_ROLE_ENGINEER, "GET", "/readings?site_id={site}", 200),
    (AUTH_ROLE_SERVICE, "GET", "/alarms/site/{site}", 200),
    (AUTH_ROLE_SERVICE, "POST", "/alarms/site/{site}", 403),
    (AUTH_ROLE_SERVICE, "PUT", "/sites/{site}", 403),
    (AUTH_ROLE_SERVICE, "POST", "/sites", 403),
    (AUTH_ROLE_SERVICE, "GET", "/readings?site_id={site}", 200),
]


class TestPolicy:
    @pytest.mark.parametrize(("role", "method", "path", "expected"), EXPECTED)
    async def test_role_permissions_on_a_granted_site(self, role, method, path, expected):
        headers = role_headers(role, site_ids=[GRANTED_SITE])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=POLICY_APP), base_url="http://test"
        ) as client:
            response = await client.request(method, path.format(site=GRANTED_SITE), headers=headers)
        assert response.status_code == expected, response.text

    @pytest.mark.parametrize(
        ("role", "method", "path", "expected"), [e for e in EXPECTED if "{site}" in e[2]]
    )
    async def test_a_site_not_granted(self, role, method, path, expected):
        """Engineers and admins only reach their granted sites; super_admin and service all."""
        headers = role_headers(role, site_ids=[GRANTED_SITE])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=POLICY_APP), base_url="http://test"
        ) as client:
            response = await client.request(method, path.format(site=OTHER_SITE), headers=headers)
        sees_all = role in (AUTH_ROLE_SUPER_ADMIN, AUTH_ROLE_SERVICE)
        assert response.status_code == (expected if sees_all else 403), response.text

    async def test_site_access_all_reaches_every_site(self):
        headers = bearer(mint_token(roles=[AUTH_ROLE_ENGINEER], site_access="all"))
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=POLICY_APP), base_url="http://test"
        ) as client:
            assert (
                await client.get(f"/alarms/site/{OTHER_SITE}", headers=headers)
            ).status_code == 200

    async def test_an_unknown_role_has_no_permission(self):
        headers = bearer(mint_token(roles=["guest"]))
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=POLICY_APP), base_url="http://test"
        ) as client:
            response = await client.get(f"/alarms/site/{GRANTED_SITE}", headers=headers)
        assert response.status_code == 403
        assert ApiErrorResponse.model_validate(response.json()).detail.error == "ForbiddenError"


class TestPrincipal:
    @pytest.mark.parametrize(
        ("roles", "site_access", "site_ids", "site", "expected"),
        [
            ({AUTH_ROLE_SUPER_ADMIN}, "granted", set(), OTHER_SITE, True),
            ({AUTH_ROLE_SERVICE}, "granted", set(), OTHER_SITE, True),
            ({AUTH_ROLE_SITE_ADMIN}, "all", set(), OTHER_SITE, True),
            ({AUTH_ROLE_SITE_ADMIN}, "granted", {GRANTED_SITE}, GRANTED_SITE, True),
            ({AUTH_ROLE_SITE_ADMIN}, "granted", {GRANTED_SITE}, OTHER_SITE, False),
            ({AUTH_ROLE_ENGINEER}, "granted", set(), GRANTED_SITE, False),
        ],
    )
    def test_can_access_site(self, roles, site_access, site_ids, site, expected):
        principal = Principal(
            subject="1",
            roles=frozenset(roles),
            site_access=site_access,
            site_ids=frozenset(site_ids),
        )
        assert principal.can_access_site(site) is expected
