"""PostgresAskLimiter against a real (throwaway) Postgres: the shared limiter contract, plus what
only a shared database can show.

Invariant guarded: the Postgres limiter passes the same contract as the in-memory one; two
instances starting asks for the same user at the same moment never both get through (the
user's row lock serializes them); an ask needs an existing user.
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from ask_limiter_contract import ANA, CHECKS, LEASE, NOW
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine
from user_store_contract import new_user

from intelli_gateway.interfaces.ask_limiter import AskLimiter
from intelli_gateway.schemas.ask_limits import AskLimits
from intelli_gateway.services.postgres.ask_limiter import PostgresAskLimiter
from intelli_gateway.services.postgres.database import create_database_engine
from intelli_gateway.services.postgres.user_store import PostgresUserStore


@pytest.fixture
async def engine(
    database_url: str, reset: Callable[[], Awaitable[list[str]]]
) -> AsyncIterator[AsyncEngine]:
    await reset()
    engine = create_database_engine(database_url)
    users = PostgresUserStore(engine)
    created = [
        await users.create_user(new_user(name), created_at=NOW)
        for name in ("ana@example.com", "bob@example.com")
    ]
    assert [user.id for user in created] == [1, 2]
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_postgres_ask_limiter(
    check: Callable[[AskLimiter], Awaitable[None]], engine: AsyncEngine
) -> None:
    await check(PostgresAskLimiter(engine))


async def test_instances_starting_at_once_let_one_ask_through(
    engine: AsyncEngine, database_url: str
) -> None:
    # Separate limiters (as on separate instances), one engine each, racing for one user.
    del engine  # the fixture resets the database and creates the users
    engines = [create_database_engine(database_url) for _ in range(5)]
    try:
        limits = AskLimits(quota_per_hour=0, lease=LEASE)
        admissions = await asyncio.gather(
            *(PostgresAskLimiter(each).start(ANA, 1, NOW, limits) for each in engines)
        )
    finally:
        for each in engines:
            await each.dispose()
    assert sum(admission.allowed for admission in admissions) == 1
    assert {admission.refusal for admission in admissions if not admission.allowed} == {"busy"}


async def test_an_ask_needs_an_existing_user(engine: AsyncEngine) -> None:
    with pytest.raises(IntegrityError):
        await PostgresAskLimiter(engine).start(99, 1, NOW, AskLimits(quota_per_hour=3, lease=LEASE))
