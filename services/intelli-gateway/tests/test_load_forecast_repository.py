"""The in-memory LoadForecastRepository passes the shared repository contract (the Postgres one
runs the same checks in tests/integration/test_postgres_load_forecast_repository.py).

Invariant guarded: a saved run reads back equal; each interval comes from the newest run issued
at or before its start; sources are one per site (upsert), and deleting one drops its forecasts;
retention drops old runs.
"""

from collections.abc import Awaitable, Callable

import pytest
from doubles.load_forecast import InMemoryLoadForecastRepository
from load_forecast_repository_contract import CHECKS

from intelli_gateway.interfaces.load_forecast_repository import LoadForecastRepository


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_in_memory_repository(
    check: Callable[[LoadForecastRepository], Awaitable[None]],
) -> None:
    await check(InMemoryLoadForecastRepository())
