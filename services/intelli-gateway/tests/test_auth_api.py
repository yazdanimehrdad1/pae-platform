"""Login, logout, /me and the session cookie over HTTP, in process, with the in-memory user store.

Invariant guarded: login sets an HttpOnly, SameSite=Lax, path-/ cookie holding the token (never
the body); /me answers 401 without a valid cookie and the user with one; logout clears the
cookie and the old token stops working; a slid session re-issues the cookie; past the login
limits (per account, per X-Real-IP) login is 429 with Retry-After; API docs exist only
locally and dev headers are refused outside local; with
AUTH_DEV_HEADERS off every /api/v1 route but login needs a session, and with it on a cookie
still takes precedence over the headers; /me never accepts the dev headers.
"""

from collections.abc import AsyncIterator
from datetime import datetime, timedelta

import httpx
import jwt
import pytest
from doubles.fakes import FIXED_NOW, ScriptedLLMClient, make_settings
from doubles.services import build_test_services
from pydantic import ValidationError

from intelli_gateway.app import create_app
from intelli_gateway.auth.service import TOO_MANY_LOGINS
from intelli_gateway.constants.auth import (
    AUTH_LOGIN_MAX_ATTEMPTS_PER_ACCOUNT,
    AUTH_LOGIN_MAX_ATTEMPTS_PER_IP,
    AUTH_LOGIN_WINDOW,
    AUTH_ROLE_RESPONSE_HEADER,
    AUTH_SESSION_IDLE_TIMEOUT,
    AUTH_SESSION_MAX_LIFETIME,
    AUTH_TOKEN_RESPONSE_HEADER,
)
from intelli_gateway.schemas.api_models.responses import MeResponse
from intelli_gateway.wiring import Services

PASSWORD = "correct horse battery"
COOKIE = "plusdas_session"


class Clock:
    def __init__(self) -> None:
        self.now = FIXED_NOW

    def __call__(self) -> datetime:
        return self.now


async def make_client(dev_headers: bool, clock: Clock) -> tuple[httpx.AsyncClient, Services]:
    settings = make_settings(
        ANTHROPIC_API_KEY="test-key", AUTH_DEV_HEADERS=str(dev_headers).lower()
    )
    services = build_test_services(settings, llm=ScriptedLLMClient(), clock=clock)
    await services.auth.create_user(
        "ana@example.com", "Ana R", "engineer", PASSWORD, all_sites=True
    )
    await services.auth.create_user("bob@example.com", "Bob S", "engineer", PASSWORD, site_ids=[1])
    app = create_app(settings, services)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    return client, services


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
async def client(clock: Clock) -> AsyncIterator[httpx.AsyncClient]:
    client, _ = await make_client(dev_headers=False, clock=clock)
    async with client:
        yield client


async def login(client: httpx.AsyncClient, email: str = "ana@example.com") -> httpx.Response:
    return await client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})


class TestLogin:
    async def test_login_sets_an_httponly_lax_cookie_and_returns_the_user(
        self, client: httpx.AsyncClient
    ) -> None:
        response = await login(client)
        assert response.status_code == 200
        assert MeResponse.model_validate(response.json()) == MeResponse(
            id=1, email="ana@example.com", display_name="Ana R", role="engineer", all_sites=True
        )
        set_cookie = response.headers["set-cookie"]
        assert set_cookie.startswith(f"{COOKIE}=")
        for attribute in (
            "HttpOnly",
            "Path=/",
            "SameSite=lax",
            f"Max-Age={int(AUTH_SESSION_MAX_LIFETIME.total_seconds())}",
        ):
            assert attribute.lower() in set_cookie.lower()
        assert "secure" not in set_cookie.lower()
        assert response.cookies[COOKIE] not in response.text

    async def test_a_wrong_password_is_401_without_a_cookie(
        self, client: httpx.AsyncClient
    ) -> None:
        response = await client.post(
            "/api/v1/auth/login", json={"email": "ana@example.com", "password": "wrong password"}
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "wrong email or password"
        assert "set-cookie" not in response.headers


class TestMe:
    async def test_me_without_a_cookie_is_401(self, client: httpx.AsyncClient) -> None:
        assert (await client.get("/api/v1/me")).status_code == 401

    async def test_me_with_a_made_up_cookie_is_401(self, client: httpx.AsyncClient) -> None:
        client.cookies.set(COOKIE, "made-up")
        assert (await client.get("/api/v1/me")).status_code == 401

    async def test_me_is_the_logged_in_user(self, client: httpx.AsyncClient) -> None:
        await login(client, "bob@example.com")
        response = await client.get("/api/v1/me")
        assert MeResponse.model_validate(response.json()).email == "bob@example.com"

    async def test_me_ignores_the_dev_headers(self, clock: Clock) -> None:
        client, _ = await make_client(dev_headers=True, clock=clock)
        async with client:
            response = await client.get("/api/v1/me", headers={"X-User-Id": "ana@example.com"})
        assert response.status_code == 401

    async def test_a_slid_session_reissues_the_cookie(
        self, client: httpx.AsyncClient, clock: Clock
    ) -> None:
        await login(client)
        clock.now += timedelta(seconds=30)
        assert "set-cookie" not in (await client.get("/api/v1/me")).headers
        clock.now += timedelta(minutes=1)
        assert (await client.get("/api/v1/me")).headers["set-cookie"].startswith(f"{COOKIE}=")

    async def test_an_expired_session_is_401(self, client: httpx.AsyncClient, clock: Clock) -> None:
        await login(client)
        clock.now += AUTH_SESSION_IDLE_TIMEOUT
        assert (await client.get("/api/v1/me")).status_code == 401


class TestLogout:
    async def test_logout_clears_the_cookie_and_the_old_token_stops_working(
        self, client: httpx.AsyncClient
    ) -> None:
        token = (await login(client)).cookies[COOKIE]
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 204
        assert response.headers["set-cookie"].startswith(f'{COOKIE}=""')
        client.cookies.set(COOKIE, token)  # a copy kept somewhere else
        assert (await client.get("/api/v1/me")).status_code == 401

    async def test_logout_without_a_session_is_still_204(self, client: httpx.AsyncClient) -> None:
        assert (await client.post("/api/v1/auth/logout")).status_code == 204

    async def test_disabling_the_user_ends_the_session_at_once(self, clock: Clock) -> None:
        client, services = await make_client(dev_headers=False, clock=clock)
        async with client:
            await login(client)
            await services.auth.set_disabled("ana@example.com", True)
            assert (await client.get("/api/v1/me")).status_code == 401


class TestProtectedRoutes:
    @pytest.mark.parametrize("path", ["/api/v1/sites", "/api/v1/tools"])
    async def test_without_dev_headers_v1_routes_need_a_login(
        self, client: httpx.AsyncClient, path: str
    ) -> None:
        assert (await client.get(path, headers={"X-User-Id": "ana@example.com"})).status_code == 401
        await login(client)
        assert (await client.get(path)).status_code == 200

    async def test_health_stays_open(self, client: httpx.AsyncClient) -> None:
        assert (await client.get("/api/healthz")).status_code == 200

    async def test_with_dev_headers_a_cookie_still_takes_precedence(self, clock: Clock) -> None:
        client, _ = await make_client(dev_headers=True, clock=clock)
        async with client:
            assert (await client.get("/api/v1/sites")).status_code == 200  # the dev user
            client.cookies.set(COOKIE, "made-up")
            assert (await client.get("/api/v1/sites")).status_code == 401


class TestLoginLimits:
    async def test_over_the_account_limit_login_is_429_with_retry_after(
        self, client: httpx.AsyncClient
    ) -> None:
        wrong = {"email": "ana@example.com", "password": "wrong password"}
        for _ in range(AUTH_LOGIN_MAX_ATTEMPTS_PER_ACCOUNT):
            assert (await client.post("/api/v1/auth/login", json=wrong)).status_code == 401
        response = await login(client)
        assert response.status_code == 429
        assert response.json()["detail"] == TOO_MANY_LOGINS
        assert int(response.headers["retry-after"]) == AUTH_LOGIN_WINDOW.total_seconds()
        assert "set-cookie" not in response.headers

    async def test_the_ip_limit_counts_by_the_address_nginx_sets(
        self, client: httpx.AsyncClient
    ) -> None:
        sprayer = {"X-Real-IP": "203.0.113.9"}
        for number in range(AUTH_LOGIN_MAX_ATTEMPTS_PER_IP):
            body = {"email": f"user{number}@example.com", "password": PASSWORD}
            response = await client.post("/api/v1/auth/login", json=body, headers=sprayer)
            assert response.status_code == 401
        assert (
            await client.post(
                "/api/v1/auth/login",
                json={"email": "ana@example.com", "password": PASSWORD},
                headers=sprayer,
            )
        ).status_code == 429
        assert (await login(client)).status_code == 200  # another address


class TestDeployEnv:
    def test_dev_headers_are_refused_outside_local(self) -> None:
        with pytest.raises(ValidationError, match="AUTH_DEV_HEADERS"):
            make_settings(ANTHROPIC_API_KEY="test-key", AUTH_DEV_HEADERS="true", DEPLOY_ENV="dev")

    @pytest.mark.parametrize(
        ("deploy_env", "status"), [("local", 200), ("dev", 404), ("prod", 404)]
    )
    async def test_api_docs_are_served_only_locally(
        self, clock: Clock, deploy_env: str, status: int
    ) -> None:
        settings = make_settings(ANTHROPIC_API_KEY="test-key", DEPLOY_ENV=deploy_env)
        services = build_test_services(settings, llm=ScriptedLLMClient(), clock=clock)
        app = create_app(settings, services)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for path in ("/docs", "/redoc", "/openapi.json"):
                assert (await client.get(path)).status_code == status, path
        assert app.openapi()["info"]["version"]  # `make contract` still renders it


class TestIntrospect:
    async def test_without_a_session_it_is_401(self, client: httpx.AsyncClient) -> None:
        response = await client.get("/api/v1/auth/introspect")
        assert response.status_code == 401
        assert AUTH_TOKEN_RESPONSE_HEADER.lower() not in response.headers

    async def test_a_session_gets_a_token_nginx_forwards(self, client: httpx.AsyncClient) -> None:
        await login(client)
        response = await client.get("/api/v1/auth/introspect")
        assert response.status_code == 200
        assert response.headers[AUTH_ROLE_RESPONSE_HEADER] == "engineer"
        assert response.headers["cache-control"] == "no-store"
        token = response.headers[AUTH_TOKEN_RESPONSE_HEADER]
        keys = (await client.get("/api/.well-known/jwks.json")).json()["keys"]
        claims = jwt.decode(
            token,
            jwt.PyJWK(keys[0]).key,
            algorithms=["RS256"],
            audience="backend-ot",
            options={"verify_exp": False, "verify_nbf": False, "verify_iat": False},
        )
        assert claims["sub"] == "1" and claims["roles"] == ["engineer"]
        assert (claims["site_access"], claims["site_ids"]) == ("all", [])

    async def test_a_limited_account_carries_its_sites(self, client: httpx.AsyncClient) -> None:
        await login(client, "bob@example.com")
        token = (await client.get("/api/v1/auth/introspect")).headers[AUTH_TOKEN_RESPONSE_HEADER]
        claims = jwt.decode(token, options={"verify_signature": False})
        assert (claims["site_access"], claims["site_ids"]) == ("granted", [1])

    async def test_discovery_and_keys_need_no_login(self, client: httpx.AsyncClient) -> None:
        discovery = await client.get("/api/.well-known/openid-configuration")
        assert discovery.status_code == 200
        assert discovery.json()["jwks_uri"].endswith("/.well-known/jwks.json")
        assert (await client.get("/api/.well-known/jwks.json")).json()["keys"]
