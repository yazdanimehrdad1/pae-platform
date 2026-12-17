"""The LoginLimiter contract, shared by the in-memory double (unit tests) and Postgres
(tests/integration): every implementation must pass these checks unchanged."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from intelli_gateway.interfaces.login_limiter import LoginLimiter
from intelli_gateway.schemas.login_limits import LoginLimits

NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
WINDOW = timedelta(minutes=15)
LIMITS = LoginLimits(window=WINDOW, max_per_account=3, max_per_ip=5)
ANA, BOB = "account-ana", "account-bob"
IP_1, IP_2 = "198.51.100.1", "198.51.100.2"


async def account_is_refused_over_its_limit(limiter: LoginLimiter) -> None:
    for minute in range(3):
        assert (await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)).allowed
    refused = await limiter.start(ANA, IP_2, NOW + timedelta(minutes=5), LIMITS)
    assert not refused.allowed
    # A slot frees once the first attempt leaves the window.
    assert refused.retry_at == NOW + WINDOW


async def a_refused_attempt_is_not_counted(limiter: LoginLimiter) -> None:
    for minute in range(3):
        await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)
    for minute in range(5, 10):
        assert not (await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)).allowed
    # Only the 3 recorded attempts count: one slot frees when the first leaves the window.
    assert (await limiter.start(ANA, IP_1, NOW + WINDOW + timedelta(seconds=1), LIMITS)).allowed


async def attempts_leave_the_window(limiter: LoginLimiter) -> None:
    for minute in range(3):
        await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)
    later = NOW + WINDOW + timedelta(minutes=3)
    assert (await limiter.start(ANA, IP_1, later, LIMITS)).allowed


async def success_clears_the_account(limiter: LoginLimiter) -> None:
    for minute in range(3):
        await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)
    await limiter.succeeded(ANA)
    assert (await limiter.start(ANA, IP_1, NOW + timedelta(minutes=4), LIMITS)).allowed


async def ip_is_refused_across_accounts(limiter: LoginLimiter) -> None:
    for number in range(5):
        account = f"account-{number}"
        assert (await limiter.start(account, IP_1, NOW + timedelta(seconds=number), LIMITS)).allowed
    refused = await limiter.start("account-new", IP_1, NOW + timedelta(minutes=1), LIMITS)
    assert not refused.allowed
    assert refused.retry_at == NOW + WINDOW
    # Another address is unaffected.
    assert (await limiter.start("account-new", IP_2, NOW + timedelta(minutes=1), LIMITS)).allowed


async def accounts_dont_affect_each_other(limiter: LoginLimiter) -> None:
    for minute in range(3):
        await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)
    assert (await limiter.start(BOB, IP_2, NOW + timedelta(minutes=4), LIMITS)).allowed


async def success_of_one_account_keeps_the_others(limiter: LoginLimiter) -> None:
    for minute in range(3):
        await limiter.start(ANA, IP_1, NOW + timedelta(minutes=minute), LIMITS)
    await limiter.start(BOB, IP_1, NOW + timedelta(minutes=3), LIMITS)
    await limiter.succeeded(BOB)
    assert not (await limiter.start(ANA, IP_2, NOW + timedelta(minutes=4), LIMITS)).allowed


CHECKS: list[Callable[[LoginLimiter], Awaitable[None]]] = [
    account_is_refused_over_its_limit,
    a_refused_attempt_is_not_counted,
    attempts_leave_the_window,
    success_clears_the_account,
    ip_is_refused_across_accounts,
    accounts_dont_affect_each_other,
    success_of_one_account_keeps_the_others,
]
