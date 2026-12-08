"""The AskLimiter contract, shared by the in-memory double (unit tests) and Postgres
(tests/integration): every implementation must pass these checks unchanged. Users 1 and 2 must
exist (the Postgres fixture creates them)."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from intelli_gateway.interfaces.ask_limiter import AskLimiter
from intelli_gateway.schemas.ask_limits import AskLimits

ANA, BOB = 1, 2
NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
LEASE = timedelta(minutes=3)
LIMITS = AskLimits(quota_per_hour=3, lease=LEASE)


async def ask(
    limiter: AskLimiter, at: datetime, user_id: int = ANA, limits: AskLimits = LIMITS
) -> bool:
    """Starts and finishes one ask; whether it was allowed."""
    admission = await limiter.start(user_id, 1, at, limits)
    if admission.lease_token is not None:
        await limiter.finish(user_id, admission.lease_token)
    return admission.allowed


async def quota_refuses_the_ask_over_the_hourly_limit(limiter: AskLimiter) -> None:
    for minute in range(3):
        assert await ask(limiter, NOW + timedelta(minutes=minute))
    refused = await limiter.start(ANA, 1, NOW + timedelta(minutes=10), LIMITS)
    assert not refused.allowed
    assert refused.refusal == "quota"
    assert refused.lease_token is None
    # A slot frees once the first ask is an hour old.
    assert refused.retry_at == NOW + timedelta(hours=1)


async def a_refused_ask_is_not_counted(limiter: AskLimiter) -> None:
    for minute in range(3):
        assert await ask(limiter, NOW + timedelta(minutes=minute))
    for minute in range(10, 20):
        assert not await ask(limiter, NOW + timedelta(minutes=minute))
    # Refusals used nothing: once the first ask is an hour old, one more fits.
    assert await ask(limiter, NOW + timedelta(hours=1, seconds=1))
    assert not await ask(limiter, NOW + timedelta(hours=1, seconds=2))


async def the_hour_is_rolling(limiter: AskLimiter) -> None:
    for minute in (0, 30, 50):
        assert await ask(limiter, NOW + timedelta(minutes=minute))
    assert not await ask(limiter, NOW + timedelta(minutes=59))
    assert await ask(limiter, NOW + timedelta(minutes=60, seconds=1))
    # The asks at :30 and :50 and 1:00 are still in the hour.
    assert not await ask(limiter, NOW + timedelta(minutes=89))
    refused = await limiter.start(ANA, 1, NOW + timedelta(minutes=89), LIMITS)
    assert refused.retry_at == NOW + timedelta(minutes=90)


async def users_are_limited_separately(limiter: AskLimiter) -> None:
    for minute in range(3):
        assert await ask(limiter, NOW + timedelta(minutes=minute))
    assert not await ask(limiter, NOW + timedelta(minutes=5))
    assert await ask(limiter, NOW + timedelta(minutes=5), user_id=BOB)


async def quota_zero_means_no_hourly_limit(limiter: AskLimiter) -> None:
    unlimited = AskLimits(quota_per_hour=0, lease=LEASE)
    for second in range(20):
        assert await ask(limiter, NOW + timedelta(seconds=second), limits=unlimited)


async def one_ask_at_a_time(limiter: AskLimiter) -> None:
    unlimited = AskLimits(quota_per_hour=0, lease=LEASE)
    running = await limiter.start(ANA, 1, NOW, unlimited)
    assert running.allowed and running.lease_token is not None
    busy = await limiter.start(ANA, 2, NOW + timedelta(seconds=5), unlimited)
    assert not busy.allowed
    assert busy.refusal == "busy"
    assert busy.retry_at == NOW + LEASE
    # Another user is not held up.
    assert await ask(limiter, NOW + timedelta(seconds=5), user_id=BOB, limits=unlimited)
    await limiter.finish(ANA, running.lease_token)
    assert await ask(limiter, NOW + timedelta(seconds=6), limits=unlimited)


async def an_abandoned_lease_expires(limiter: AskLimiter) -> None:
    unlimited = AskLimits(quota_per_hour=0, lease=LEASE)
    assert (await limiter.start(ANA, 1, NOW, unlimited)).allowed  # never finished
    assert not await ask(limiter, NOW + LEASE - timedelta(seconds=1), limits=unlimited)
    assert await ask(limiter, NOW + LEASE + timedelta(seconds=1), limits=unlimited)


async def a_stale_finish_keeps_the_newer_lease(limiter: AskLimiter) -> None:
    unlimited = AskLimits(quota_per_hour=0, lease=LEASE)
    abandoned = await limiter.start(ANA, 1, NOW, unlimited)
    assert abandoned.lease_token is not None
    later = NOW + LEASE + timedelta(seconds=1)
    current = await limiter.start(ANA, 1, later, unlimited)
    assert current.allowed
    # The first ask finishing late must not free the second one's lease.
    await limiter.finish(ANA, abandoned.lease_token)
    assert not await ask(limiter, later + timedelta(seconds=1), limits=unlimited)


async def finishing_twice_is_harmless(limiter: AskLimiter) -> None:
    admission = await limiter.start(ANA, 1, NOW, LIMITS)
    assert admission.lease_token is not None
    await limiter.finish(ANA, admission.lease_token)
    await limiter.finish(ANA, admission.lease_token)
    assert await ask(limiter, NOW + timedelta(seconds=1))


CHECKS: list[Callable[[AskLimiter], Awaitable[None]]] = [
    quota_refuses_the_ask_over_the_hourly_limit,
    a_refused_ask_is_not_counted,
    the_hour_is_rolling,
    users_are_limited_separately,
    quota_zero_means_no_hourly_limit,
    one_ask_at_a_time,
    an_abandoned_lease_expires,
    a_stale_finish_keeps_the_newer_lease,
    finishing_twice_is_harmless,
]
