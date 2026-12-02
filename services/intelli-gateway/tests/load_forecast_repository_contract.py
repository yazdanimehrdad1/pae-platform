"""The LoadForecastRepository contract, shared by the in-memory fake (unit tests) and Postgres
(tests/integration): every implementation must pass these checks unchanged."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from intelli_gateway.interfaces.load_forecast_repository import LoadForecastRepository
from intelli_gateway.schemas.load_forecast import LoadForecast, LoadInterval, LoadSource

ISSUED = datetime(2026, 6, 15, 10, 0, tzinfo=UTC)
STEP = timedelta(minutes=15)
FAR = ISSUED + timedelta(days=30)


def forecast(issued_at: datetime = ISSUED, site_id: int = 1001, intervals: int = 4) -> LoadForecast:
    """A run whose first interval starts at its issue time: 100 kW, +1 kW per interval."""
    return LoadForecast(
        site_id=site_id,
        issued_at=issued_at,
        resolution_minutes=15,
        intervals=tuple(
            LoadInterval(
                interval_start=issued_at + index * STEP,
                interval_end=issued_at + (index + 1) * STEP,
                load_kw=100.0 + index,
                days_used=10,
            )
            for index in range(intervals)
        ),
    )


def source(site_id: int = 1001, point_id: int = 410) -> LoadSource:
    return LoadSource(
        site_id=site_id, device_id=41, point_id=point_id, updated_by="7", updated_at=ISSUED
    )


async def reads_back_what_was_saved(repository: LoadForecastRepository) -> None:
    saved = forecast()
    await repository.save(saved)
    assert await repository.as_forecast(1001, ISSUED, FAR) == saved
    assert await repository.as_forecast(1002, ISSUED, FAR) is None


async def newest_run_wins_from_its_issue_time(repository: LoadForecastRepository) -> None:
    await repository.save(forecast())
    later = ISSUED + 2 * STEP
    await repository.save(forecast(issued_at=later))
    result = await repository.as_forecast(1001, ISSUED, FAR)
    assert result is not None
    assert result.issued_at == later
    assert [interval.load_kw for interval in result.intervals] == [
        100.0,
        101.0,
        100.0,
        101.0,
        102.0,
        103.0,
    ]


async def sources_are_upserted_listed_and_deleted(repository: LoadForecastRepository) -> None:
    await repository.set_source(source())
    await repository.set_source(source(point_id=412))
    await repository.set_source(source(site_id=1002))
    assert await repository.get_source(1001) == source(point_id=412)
    assert [item.site_id for item in await repository.list_sources()] == [1001, 1002]
    await repository.save(forecast())
    assert await repository.delete_source(1001)
    assert not await repository.delete_source(1001)
    assert await repository.get_source(1001) is None
    assert await repository.as_forecast(1001, ISSUED, FAR) is None  # its forecasts went too


async def retention_drops_old_runs(repository: LoadForecastRepository) -> None:
    await repository.save(forecast())
    await repository.save(forecast(issued_at=ISSUED + timedelta(days=2)))
    assert await repository.delete_issued_before(ISSUED + timedelta(days=1)) == 1
    result = await repository.as_forecast(1001, ISSUED, FAR)
    assert result is not None and result.issued_at == ISSUED + timedelta(days=2)


CHECKS: list[Callable[[LoadForecastRepository], Awaitable[None]]] = [
    reads_back_what_was_saved,
    newest_run_wins_from_its_issue_time,
    sources_are_upserted_listed_and_deleted,
    retention_drops_old_runs,
]
