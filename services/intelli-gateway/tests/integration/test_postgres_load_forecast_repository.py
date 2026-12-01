"""PostgresLoadForecastRepository against a real (throwaway) Postgres: the shared repository
contract.

Invariant guarded: the Postgres repository behaves exactly like the in-memory one (as-forecast
selection, pruning, source upsert and delete, retention).
"""

from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from load_forecast_repository_contract import CHECKS

from intelli_gateway.interfaces.load_forecast_repository import LoadForecastRepository
from intelli_gateway.services.postgres.database import create_database_engine
from intelli_gateway.services.postgres.load_forecast_repository import (
    PostgresLoadForecastRepository,
)


@pytest.fixture
async def load_repository(
    database_url: str, reset: Callable[[], Awaitable[list[str]]]
) -> AsyncIterator[PostgresLoadForecastRepository]:
    await reset()
    repository = PostgresLoadForecastRepository(create_database_engine(database_url))
    try:
        yield repository
    finally:
        await repository.aclose()


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_postgres_repository(
    load_repository: PostgresLoadForecastRepository,
    check: Callable[[LoadForecastRepository], Awaitable[None]],
) -> None:
    await check(load_repository)
