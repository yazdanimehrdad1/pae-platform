"""Sign-in security over HTTP: two-factor sign-in (TOTP), logged-in browsers, the auth event log,
site grants, and the cross-site request check.

Invariants guarded:
- an account with a second factor needs a fresh code at every login; a code works once;
- an admin or super admin without one may log in only to set one up (403 mfa_setup_required on
  everything else);
- only super admins manage accounts, site grants and the event log; a failed login never records
  the typed email;
- an account limited to some sites sees, and administers, only those;
- a browser request from another site can't change anything."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import httpx
import pytest
from doubles.accounts import Authenticator, create_admin
from doubles.fakes import FIXED_NOW, ScriptedLLMClient, make_settings
from doubles.services import build_test_services

from intelli_gateway.app import create_app
from intelli_gateway.auth import totp
from intelli_gateway.schemas.api_models.responses import AuditEvent
from intelli_gateway.wiring import Services

PASSWORD = "correct horse battery"
ROOT = "root@example.com"
SITE_ADMIN = "sam@example.com"
ENGINEER = "ana@example.com"
LIMITED = "lee@example.com"
COOKIE = "plusdas_session"


class Clock:
    def __init__(self) -> None:
        self.now = FIXED_NOW

    def __call__(self) -> datetime:
        return self.now


@dataclass
class Setup:
    services: Services
    transport: httpx.ASGITransport
    clock: Clock
    authenticators: dict[str, Authenticator] = field(default_factory=dict[str, Authenticator])

    def login_body(self, email: str, password: str = PASSWORD) -> dict[str, str]:
        body = {"email": email, "password": password}
        if email in self.authenticators:
            body["code"] = self.authenticators[email].code()
        return body

    @asynccontextmanager
    async def client(self, email: str | None = None) -> AsyncIterator[httpx.AsyncClient]:
        async with httpx.AsyncClient(transport=self.transport, base_url="http://test") as client:
            if email:
                response = await client.post("/api/v1/auth/login", json=self.login_body(email))
                assert response.status_code == 200, response.text
            yield client

    async def user_id(self, email: str) -> int:
        users = await self.services.auth.list_users()
        return next(user.id for user in users if user.email == email)


@pytest.fixture
async def setup() -> Setup:
    clock = Clock()
    settings = make_settings(ANTHROPIC_API_KEY="test-key")
    services = build_test_services(settings, llm=ScriptedLLMClient(), clock=clock)
    _, root = await create_admin(services.auth, ROOT, "Root", PASSWORD)
    _, site_admin = await create_admin(
        services.auth, SITE_ADMIN, "Sam", PASSWORD, "site_admin", site_ids=[1]
    )
    await services.auth.create_user(ENGINEER, "Ana", "engineer", PASSWORD, all_sites=True)
    await services.auth.create_user(LIMITED, "Lee", "engineer", PASSWORD, site_ids=[2])
    return Setup(
        services,
        httpx.ASGITransport(app=create_app(settings, services)),
        clock,
        {ROOT: root, SITE_ADMIN: site_admin},
    )


async def enroll(client: httpx.AsyncClient) -> str:
    """Sets up the logged-in account's second factor; returns its secret. The setup uses the
    oldest step the server still accepts, so the next login can use a newer one."""
    secret = (await client.post("/api/v1/me/mfa/setup")).json()["secret"]
    step = totp.time_step(FIXED_NOW) - 1
    confirmed = await client.post(
        "/api/v1/me/mfa/confirm", json={"code": totp.code_at(secret, step)}
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["mfa_enabled"] is True
    return secret


class TestSecondFactor:
    async def test_an_engineer_may_add_one_then_every_login_needs_a_code(
        self, setup: Setup
    ) -> None:
        async with setup.client(ENGINEER) as ana:
            assert (await ana.get("/api/v1/me")).json()["mfa_enabled"] is False
            secret = await enroll(ana)
        async with setup.client() as browser:
            without = await browser.post(
                "/api/v1/auth/login", json={"email": ENGINEER, "password": PASSWORD}
            )
            assert without.status_code == 401
            assert without.json()["code"] == "mfa_required"
            assert "set-cookie" not in without.headers
            code = totp.code_at(secret, totp.time_step(FIXED_NOW))
            wrong = await browser.post(
                "/api/v1/auth/login",
                json={"email": ENGINEER, "password": PASSWORD, "code": "000000"},
            )
            assert wrong.status_code == 401 and wrong.json().get("code") is None
            body = {"email": ENGINEER, "password": PASSWORD, "code": code}
            assert (await browser.post("/api/v1/auth/login", json=body)).status_code == 200
            # The same code again (seen over a shoulder, or replayed): refused.
            replay = await browser.post("/api/v1/auth/login", json=body)
            assert replay.status_code == 401

    async def test_an_engineer_turns_it_off_with_a_current_code(self, setup: Setup) -> None:
        async with setup.client(ENGINEER) as ana:
            secret = await enroll(ana)
            stale = totp.code_at(secret, totp.time_step(FIXED_NOW) - 1)  # used by the setup
            assert (
                await ana.post("/api/v1/me/mfa/disable", json={"code": stale})
            ).status_code == 422
            current = totp.code_at(secret, totp.time_step(FIXED_NOW))
            assert (
                await ana.post("/api/v1/me/mfa/disable", json={"code": current})
            ).status_code == 204
            assert (await ana.get("/api/v1/me")).json()["mfa_enabled"] is False

    async def test_an_admin_cannot_turn_it_off(self, setup: Setup) -> None:
        async with setup.client(SITE_ADMIN) as sam:
            code = setup.authenticators[SITE_ADMIN].code()
            response = await sam.post("/api/v1/me/mfa/disable", json={"code": code})
            assert response.status_code == 403

    async def test_an_admin_without_one_may_only_set_it_up(self, setup: Setup) -> None:
        await setup.services.auth.create_user(
            "new@example.com", "New", "site_admin", PASSWORD, site_ids=[1]
        )
        async with setup.client("new@example.com") as new_admin:
            me = (await new_admin.get("/api/v1/me")).json()
            assert (me["mfa_enabled"], me["mfa_setup_required"]) == (False, True)
            blocked = await new_admin.get("/api/v1/sites")
            assert blocked.status_code == 403
            assert blocked.json()["code"] == "mfa_setup_required"
            assert (await new_admin.get("/api/v1/auth/introspect")).status_code == 403
            await enroll(new_admin)
            assert (await new_admin.get("/api/v1/sites")).status_code == 200
            assert (await new_admin.get("/api/v1/auth/introspect")).status_code == 200

    async def test_a_super_admin_resets_a_lost_one(self, setup: Setup) -> None:
        sam_id = await setup.user_id(SITE_ADMIN)
        async with setup.client(SITE_ADMIN) as sam, setup.client(ROOT) as root:
            assert (await sam.delete(f"/api/v1/users/{sam_id}/mfa")).status_code == 403
            assert (await root.delete(f"/api/v1/users/{sam_id}/mfa")).status_code == 204
            assert (await sam.get("/api/v1/me")).status_code == 401  # its sessions ended
        async with setup.client() as browser:
            again = await browser.post(
                "/api/v1/auth/login", json={"email": SITE_ADMIN, "password": PASSWORD}
            )
            assert again.status_code == 200
            assert again.json()["mfa_setup_required"] is True


class TestSessions:
    async def test_list_and_log_out_everywhere_else(self, setup: Setup) -> None:
        async with (
            setup.client(ENGINEER) as laptop,
            setup.client(ENGINEER) as phone,
            setup.client(ENGINEER) as tablet,
        ):
            sessions = (await laptop.get("/api/v1/me/sessions")).json()
            assert len(sessions) == 3
            assert [session["current"] for session in sessions].count(True) == 1
            assert all(len(session["session_id"]) == 32 for session in sessions)

            phone_id = next(
                session["session_id"]
                for session in (await phone.get("/api/v1/me/sessions")).json()
                if session["current"]
            )
            assert (await laptop.delete(f"/api/v1/me/sessions/{phone_id}")).status_code == 204
            assert (await phone.get("/api/v1/me")).status_code == 401
            assert (await laptop.delete("/api/v1/me/sessions/unknown")).status_code == 404

            ended = await laptop.delete("/api/v1/me/sessions")
            assert ended.json() == {"ended": 1}
            assert (await tablet.get("/api/v1/me")).status_code == 401
            assert (await laptop.get("/api/v1/me")).status_code == 200

    async def test_nobody_sees_or_ends_anothers_sessions(self, setup: Setup) -> None:
        async with setup.client(ENGINEER) as ana, setup.client(LIMITED) as lee:
            lee_id = next(
                session["session_id"] for session in (await lee.get("/api/v1/me/sessions")).json()
            )
            assert len((await ana.get("/api/v1/me/sessions")).json()) == 1
            assert (await ana.delete(f"/api/v1/me/sessions/{lee_id}")).status_code == 404
            assert (await lee.get("/api/v1/me")).status_code == 200

    async def test_a_session_ends_when_idle(self, setup: Setup) -> None:
        async with setup.client(ENGINEER) as ana:
            setup.clock.now += timedelta(hours=8)
            assert (await ana.get("/api/v1/me")).status_code == 401


class TestEventLog:
    async def test_logins_and_account_changes_are_recorded_for_super_admins(
        self, setup: Setup
    ) -> None:
        async with setup.client() as stranger:
            await stranger.post(
                "/api/v1/auth/login",
                json={"email": "typo-password-in-email@example.com", "password": "x" * 12},
            )
        lee_id = await setup.user_id(LIMITED)
        async with setup.client(ROOT) as root, setup.client(ENGINEER) as ana:
            await root.put(f"/api/v1/users/{lee_id}/sites", json={"all_sites": True})
            assert (await ana.get("/api/v1/audit-events")).status_code == 403
            assert (await root.get("/api/v1/auth-events")).status_code == 404  # the old route
            page = (await root.get("/api/v1/audit-events")).json()
        root_id = await setup.user_id(ROOT)
        events = page["events"]
        actions = [event["action"] for event in events]
        assert actions[:3] == ["site_access_changed", "login", "login"]  # newest first
        assert "site_access_changed" in actions and "login_failed" in actions
        assert page["next_before"] is None  # fewer than a page
        failed = next(event for event in events if event["action"] == "login_failed")
        assert (failed["actor"], failed["actor_roles"]) == (None, [])
        assert (failed["target"], failed["target_params"]) == ("", {})
        assert failed["outcome"] == "refused"
        assert "typo-password" not in str(events)
        changed = next(event for event in events if event["action"] == "site_access_changed")
        assert changed == {
            "id": changed["id"],
            "occurred_at": changed["occurred_at"],
            "source": "intelli-gateway",
            "actor": str(root_id),
            "actor_roles": ["super_admin"],
            "action": "site_access_changed",
            "target": "user",
            "target_params": {"user_id": str(lee_id)},
            "site_id": None,
            "outcome": "ok",
            "detail": "all sites",
            "client_ip": changed["client_ip"],
        }
        assert list(changed) == list(AuditEvent.model_fields)  # the standard field order

    async def test_pages_back_with_next_before(self, setup: Setup) -> None:
        async with setup.client(ROOT) as root:
            first = (await root.get("/api/v1/audit-events", params={"limit": 2})).json()
            assert len(first["events"]) == 2
            assert first["next_before"] == first["events"][-1]["id"]
            older = await root.get(
                "/api/v1/audit-events", params={"limit": 2, "before": first["next_before"]}
            )
            assert older.json()["events"][0]["id"] < first["next_before"]
            assert (await root.get("/api/v1/audit-events", params={"limit": 0})).status_code == 422
            too_many = await root.get("/api/v1/audit-events", params={"limit": 501})
            assert too_many.status_code == 422


class TestSiteGrants:
    async def test_a_limited_account_sees_only_its_sites(self, setup: Setup) -> None:
        async with setup.client(LIMITED) as lee, setup.client(ENGINEER) as ana:
            assert [site["site_id"] for site in (await lee.get("/api/v1/sites")).json()] == [2]
            assert len((await ana.get("/api/v1/sites")).json()) == 2
            assert (await lee.get("/api/v1/sites/1/forecast/health")).status_code in (403, 404)

    async def test_a_site_admin_configures_only_its_sites(self, setup: Setup) -> None:
        async with setup.client(SITE_ADMIN) as sam:
            assert (await sam.get("/api/v1/sites/1/knowledge")).status_code == 200
            assert (await sam.get("/api/v1/sites/2/knowledge")).status_code == 403
            assert (await sam.get("/api/v1/users")).status_code == 403
            profiles = (await sam.get("/api/v1/site-profiles")).json()
            assert [profile["site_id"] for profile in profiles] == [1]

    async def test_only_super_admins_grant_sites(self, setup: Setup) -> None:
        lee_id = await setup.user_id(LIMITED)
        path = f"/api/v1/users/{lee_id}/sites"
        async with setup.client(SITE_ADMIN) as sam, setup.client(ROOT) as root:
            assert (
                await sam.put(path, json={"all_sites": False, "site_ids": [1]})
            ).status_code == 403
            granted = await root.put(path, json={"all_sites": False, "site_ids": [2, 1, 2]})
            assert granted.status_code == 200
            assert (granted.json()["all_sites"], granted.json()["site_ids"]) == (False, [1, 2])
            bad = await root.put(path, json={"all_sites": False, "site_ids": [0]})
            assert bad.status_code == 422

    async def test_a_super_admin_always_sees_every_site(self, setup: Setup) -> None:
        async with setup.client(ROOT) as root:
            me = (await root.get("/api/v1/me")).json()
            assert (me["role"], me["all_sites"]) == ("super_admin", True)


class TestCrossSiteRequests:
    @pytest.mark.parametrize(
        "headers",
        [
            {"Sec-Fetch-Site": "cross-site"},
            {"Sec-Fetch-Site": "same-site"},
            {"Origin": "https://evil.example"},
            {"Origin": "null"},
        ],
    )
    async def test_a_change_from_another_site_is_refused(
        self, setup: Setup, headers: dict[str, str]
    ) -> None:
        async with setup.client(ENGINEER) as ana:
            response = await ana.post("/api/v1/auth/logout", headers=headers)
            assert response.status_code == 403
            assert response.json()["code"] == "cross_site"
            assert (await ana.get("/api/v1/me")).status_code == 200  # still logged in

    @pytest.mark.parametrize(
        "headers",
        [
            {"Sec-Fetch-Site": "same-origin", "Origin": "http://test"},
            {"Origin": "http://test:5173"},  # nginx forwards the host without its port
            {},  # not a browser: no cookie an attacker could borrow
        ],
    )
    async def test_our_own_pages_and_non_browsers_go_through(
        self, setup: Setup, headers: dict[str, str]
    ) -> None:
        async with setup.client(ENGINEER) as ana:
            assert (await ana.post("/api/v1/auth/logout", headers=headers)).status_code == 204

    async def test_reading_from_another_site_is_not_this_checks_job(self, setup: Setup) -> None:
        async with setup.client(ENGINEER) as ana:
            response = await ana.get("/api/v1/me", headers={"Sec-Fetch-Site": "cross-site"})
            assert response.status_code == 200
