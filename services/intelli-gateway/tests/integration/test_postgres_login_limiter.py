"""PostgresLoginLimiter against a real (throwaway) Postgres: the shared limiter contract, plus what
only a shared database can show.

Invariant guarded: the Postgres limiter passes the same contract as the in-memory one; instances
racing attempts for one account never let more than max_per_account through (the advisory lock on
the account key serializes them).
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from login_limiter_contract import ANA, CHECKS, IP_1, LIMITS, NOW
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.interfaces.login_limiter import LoginLimiter
from intelli_gateway.services.postgres.database import create_database_engine
from intelli_gateway.services.postgres.login_limiter import PostgresLoginLimiter


@pytest.fixture
async def engine(
    database_url: str, reset: Callable[[], Awaitable[list[str]]]
) -> AsyncIterator[AsyncEngine]:
    await reset()
    engine = create_database_engine(database_url)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_postgres_login_limiter(
    check: Callable[[LoginLimiter], Awaitable[None]], engine: AsyncEngine
) -> None:
    await check(PostgresLoginLimiter(engine))


async def test_instances_racing_one_account_stay_within_the_limit(
    engine: AsyncEngine, database_url: str
) -> None:
    # Separate limiters (as on separate instances), one engine each, racing for one account.
    del engine  # the fixture resets the database
    engines = [create_database_engine(database_url) for _ in range(8)]
    try:
        admissions = await asyncio.gather(
            *(PostgresLoginLimiter(each).start(ANA, IP_1, NOW, LIMITS) for each in engines)
        )
    finally:
        for each in engines:
            await each.dispose()
    assert sum(admission.allowed for admission in admissions) == LIMITS.max_per_account
