"""The auth event log as standard audit events, and its 30-day retention.

Invariants guarded:
- an auth event maps to the standard AuditEvent shape (shared with backend-ot): the actor is the
  token subject (the user id as text) with the role it had then, a failed or refused login is
  "refused", a target user is ("user", {"user_id": ...});
- the auth service records the actor's role at the time, also when it only has the actor's id;
- events older than AUDIT_EVENTS_RETENTION_DAYS are pruned, by the prune job at startup and then
  every interval."""

import asyncio
from datetime import datetime, timedelta

import pytest
from doubles.auth_event_log import InMemoryAuthEventLog
from doubles.fakes import FIXED_NOW
from doubles.user_store import InMemoryUserStore

from intelli_gateway.api.routers.security import audit_event
from intelli_gateway.auth.service import AuthService
from intelli_gateway.constants.audit_events import (
    AUDIT_EVENTS_PRUNE_INTERVAL_MINUTES,
    AUDIT_EVENTS_RETENTION_DAYS,
)
from intelli_gateway.schemas.users import AuthAction, AuthEvent, StoredAuthEvent
from intelli_gateway.utils.refresh_job import audit_events_prune_job

PASSWORD = "correct horse battery"
RETENTION = timedelta(days=AUDIT_EVENTS_RETENTION_DAYS)


class Clock:
    def __init__(self) -> None:
        self.now = FIXED_NOW

    def __call__(self) -> datetime:
        return self.now


def stored(action: AuthAction, **fields: object) -> StoredAuthEvent:
    return StoredAuthEvent.model_validate(
        {"id": 7, "occurred_at": FIXED_NOW, "action": action, **fields}
    )


class TestMapping:
    def test_an_account_change_by_a_super_admin(self) -> None:
        event = audit_event(
            stored(
                "site_access_changed",
                actor_user_id=1,
                target_user_id=4,
                actor_role="super_admin",
                detail="sites 2",
                client_ip="198.51.100.7",
            )
        )
        assert event.model_dump() == {
            "id": 7,
            "occurred_at": FIXED_NOW,
            "source": "intelli-gateway",
            "actor": "1",
            "actor_roles": ["super_admin"],
            "action": "site_access_changed",
            "target": "user",
            "target_params": {"user_id": "4"},
            "site_id": None,
            "outcome": "ok",
            "detail": "sites 2",
            "client_ip": "198.51.100.7",
        }

    @pytest.mark.parametrize("action", ["login_failed", "login_refused"])
    def test_a_failed_or_refused_login_is_refused_and_has_no_actor(
        self, action: AuthAction
    ) -> None:
        event = audit_event(stored(action))
        assert (event.outcome, event.actor, event.actor_roles) == ("refused", None, [])
        assert (event.target, event.target_params, event.client_ip) == ("", {}, None)

    def test_a_failed_login_on_a_known_account_names_its_target(self) -> None:
        event = audit_event(stored("login_failed", target_user_id=3, detail="wrong code"))
        assert (event.target, event.target_params) == ("user", {"user_id": "3"})

    def test_an_older_event_without_a_role_has_no_roles(self) -> None:
        event = audit_event(stored("logout", actor_user_id=2, target_user_id=2))
        assert (event.actor, event.actor_roles, event.outcome) == ("2", [], "ok")


class TestRecordedRoles:
    async def test_the_actors_role_is_recorded_whether_or_not_the_caller_had_the_user(
        self,
    ) -> None:
        events = InMemoryAuthEventLog()
        auth = AuthService(InMemoryUserStore(), Clock(), events=events)
        root = await auth.create_user("root@example.com", "Root", "super_admin", PASSWORD)
        ana = await auth.create_user(
            "ana@example.com", "Ana", "engineer", PASSWORD, actor_id=root.id
        )
        await auth.login("ana@example.com", PASSWORD)  # the caller has the user
        _, token = await auth.login("root@example.com", PASSWORD)
        await auth.logout(token)  # only the id: looked up
        await auth.set_site_access(root, ana.id, all_sites=True, site_ids=[])
        roles = [(event.action, event.actor_role) for event in events.events]
        assert roles == [
            ("user_created", None),  # nobody logged in (the bootstrap)
            ("user_created", "super_admin"),
            ("login", "engineer"),
            ("login", "super_admin"),
            ("logout", "super_admin"),
            ("site_access_changed", "super_admin"),
        ]


class TestRetention:
    async def test_events_older_than_the_retention_are_pruned(self) -> None:
        clock = Clock()
        events = InMemoryAuthEventLog()
        auth = AuthService(InMemoryUserStore(), clock, events=events)
        for age in (RETENTION + timedelta(minutes=1), RETENTION, timedelta(days=1)):
            await events.record(AuthEvent(occurred_at=FIXED_NOW - age, action="login"))
        assert await auth.prune_events() == 1
        assert [FIXED_NOW - event.occurred_at for event in events.events] == [
            RETENTION,
            timedelta(days=1),
        ]

    async def test_the_job_prunes_at_startup(self) -> None:
        assert AUDIT_EVENTS_PRUNE_INTERVAL_MINUTES == 24 * 60  # then daily
        events = InMemoryAuthEventLog()
        auth = AuthService(InMemoryUserStore(), Clock(), events=events)
        await events.record(AuthEvent(occurred_at=FIXED_NOW - 2 * RETENTION, action="login"))
        job = audit_events_prune_job(auth)
        job.start()
        try:
            async with asyncio.timeout(2):
                while events.events:
                    await asyncio.sleep(0.005)
        finally:
            await job.stop()

    def test_a_disabled_prune_job_never_starts(self) -> None:
        job = audit_events_prune_job(AuthService(InMemoryUserStore(), Clock()), 0)
        job.start()
        assert job._task is None  # pyright: ignore[reportPrivateUsage]
