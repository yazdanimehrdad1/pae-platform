"""The AuthEventLog contract, shared by the in-memory double (unit tests) and Postgres
(tests/integration): every implementation must pass these checks unchanged."""

from datetime import UTC, datetime, timedelta

from intelli_gateway.interfaces.auth_event_log import AuthEventLog
from intelli_gateway.schemas.users import AuthAction, AuthEvent

NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)


def event(action: AuthAction, minutes: int = 0) -> AuthEvent:
    return AuthEvent(
        occurred_at=NOW + timedelta(minutes=minutes),
        action=action,
        actor_user_id=1,
        target_user_id=2,
        actor_role="super_admin",
        detail="sites 1, 2",
        client_ip="198.51.100.7",
    )


async def records_and_lists_newest_first(log: AuthEventLog) -> None:
    await log.record(event("login"))
    await log.record(event("site_access_changed", 1))
    await log.record(event("logout", 2))
    listed = await log.list_events()
    assert [stored.action for stored in listed] == ["logout", "site_access_changed", "login"]
    assert listed[1].model_dump(exclude={"id"}) == event("site_access_changed", 1).model_dump()


async def pages_back_with_before_id(log: AuthEventLog) -> None:
    for minutes in range(5):
        await log.record(event("login", minutes))
    first_page = await log.list_events(limit=2)
    assert len(first_page) == 2
    second_page = await log.list_events(before_id=first_page[-1].id, limit=2)
    assert len(second_page) == 2 and second_page[0].id < first_page[-1].id
    assert len(await log.list_events(before_id=second_page[-1].id, limit=10)) == 1


async def records_a_failed_login_without_anyone(log: AuthEventLog) -> None:
    await log.record(AuthEvent(occurred_at=NOW, action="login_failed"))
    (stored,) = await log.list_events()
    assert (stored.actor_user_id, stored.target_user_id, stored.detail) == (None, None, "")
    assert stored.actor_role is None


async def prunes_only_events_older_than_the_cutoff(log: AuthEventLog) -> None:
    await log.record(event("login", -60))
    await log.record(event("logout", -1))
    await log.record(event("login", 0))  # exactly at the cutoff: kept
    await log.record(event("logout", 5))
    assert await log.prune_older_than(NOW) == 2
    assert [stored.action for stored in await log.list_events()] == ["logout", "login"]
    assert await log.prune_older_than(NOW) == 0


async def keeps_ids_increasing_after_a_prune(log: AuthEventLog) -> None:
    await log.record(event("login", -10))
    await log.record(event("logout", -5))
    (newest,) = await log.list_events(limit=1)
    await log.prune_older_than(NOW)
    await log.record(event("login"))
    (after,) = await log.list_events()
    assert after.id > newest.id


CHECKS = [
    records_and_lists_newest_first,
    pages_back_with_before_id,
    records_a_failed_login_without_anyone,
    prunes_only_events_older_than_the_cutoff,
    keeps_ids_increasing_after_a_prune,
]
