"""PostgresAuthEventLog against a real (throwaway) Postgres: the shared event log contract.

Invariant guarded: the Postgres log passes the same contract as the in-memory one."""

from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from auth_event_log_contract import CHECKS
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.interfaces.auth_event_log import AuthEventLog
from intelli_gateway.services.postgres.auth_event_log import PostgresAuthEventLog
from intelli_gateway.services.postgres.database import create_database_engine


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
async def test_postgres_auth_event_log(
    check: Callable[[AuthEventLog], Awaitable[None]], engine: AsyncEngine
) -> None:
    await check(PostgresAuthEventLog(engine))
