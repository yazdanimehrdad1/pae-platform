"""Load forecast test doubles: a fictional load history and an in-memory repository with the
same semantics as the Postgres one."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from intelli_gateway.schemas.load_forecast import (
    LoadForecast,
    LoadInterval,
    LoadPointInfo,
    LoadSample,
    LoadSource,
)

SLOT = timedelta(minutes=15)
LOAD_SITE_ID = 1001
LOAD_DEVICE_ID = 41
LOAD_POINT_ID = 410  # "Site load.W", in W
NOT_POWER_POINT_ID = 411  # "Site load.V", in V


def office_load(moment: datetime) -> float:
    """A fictional site: 100 kW, 300 kW on weekdays 08:00-18:00 UTC."""
    if moment.weekday() < 5 and 8 <= moment.hour < 18:
        return 300.0
    return 100.0


class FakeLoadHistorySource:
    """One site with one load point; history is `load(slot start)` for every 15-minute slot."""

    def __init__(
        self,
        load: Callable[[datetime], float | None] = office_load,
        timezone: str = "UTC",
        fail: bool = False,
    ) -> None:
        self._load = load
        self._timezone = timezone
        self._fail = fail
        self.history_calls: list[tuple[datetime, datetime]] = []

    async def point(self, site_id: int, device_id: int, point_id: int) -> LoadPointInfo | None:
        if site_id != LOAD_SITE_ID or device_id != LOAD_DEVICE_ID:
            return None
        if point_id == LOAD_POINT_ID:
            return LoadPointInfo(device_name="Site load", point_name="W", unit="W", kw_factor=0.001)
        if point_id == NOT_POWER_POINT_ID:
            return LoadPointInfo(device_name="Site load", point_name="V", unit="V", kw_factor=None)
        return None

    async def site_timezone(self, site_id: int) -> str | None:
        return self._timezone if site_id == LOAD_SITE_ID else None

    async def history(
        self, site_id: int, device_id: int, point_id: int, start: datetime, end: datetime
    ) -> list[LoadSample]:
        self.history_calls.append((start, end))
        if self._fail:
            raise RuntimeError("history unavailable")
        samples: list[LoadSample] = []
        moment = start.astimezone(UTC)
        while moment < end:
            value = self._load(moment)
            if value is not None:
                samples.append(
                    LoadSample(interval_start=moment, interval_end=moment + SLOT, load_kw=value)
                )
            moment += SLOT
        return samples

    async def aclose(self) -> None:
        pass


class InMemoryLoadForecastRepository:
    def __init__(self) -> None:
        self.sources: dict[int, LoadSource] = {}
        self.forecasts: list[LoadForecast] = []

    async def get_source(self, site_id: int) -> LoadSource | None:
        return self.sources.get(site_id)

    async def list_sources(self) -> list[LoadSource]:
        return [self.sources[site_id] for site_id in sorted(self.sources)]

    async def set_source(self, source: LoadSource) -> None:
        self.sources[source.site_id] = source

    async def delete_source(self, site_id: int) -> bool:
        self.forecasts = [run for run in self.forecasts if run.site_id != site_id]
        return self.sources.pop(site_id, None) is not None

    async def save(self, forecast: LoadForecast) -> None:
        kept: list[LoadForecast] = []
        for run in self.forecasts:
            if run.site_id == forecast.site_id and run.issued_at <= forecast.issued_at:
                intervals = tuple(
                    interval
                    for interval in run.intervals
                    if interval.interval_start < forecast.issued_at
                )
                if not intervals:
                    continue
                run = run.model_copy(update={"intervals": intervals})
            kept.append(run)
        self.forecasts = [*kept, forecast]

    async def as_forecast(
        self, site_id: int, start: datetime, end: datetime
    ) -> LoadForecast | None:
        chosen: dict[datetime, tuple[datetime, int, LoadForecast, LoadInterval]] = {}
        for order, run in enumerate(self.forecasts):
            if run.site_id != site_id:
                continue
            for interval in run.intervals:
                begins = interval.interval_start
                if not (start <= begins < end) or run.issued_at > begins:
                    continue
                current = chosen.get(begins)
                if current is None or (run.issued_at, order) > current[:2]:
                    chosen[begins] = (run.issued_at, order, run, interval)
        if not chosen:
            return None
        newest = max(chosen.values(), key=lambda item: item[:2])[2]
        return newest.model_copy(
            update={"intervals": tuple(chosen[begins][3] for begins in sorted(chosen))}
        )

    async def delete_issued_before(self, cutoff: datetime) -> int:
        before = len(self.forecasts)
        self.forecasts = [run for run in self.forecasts if run.issued_at >= cutoff]
        return before - len(self.forecasts)

    async def aclose(self) -> None:
        pass
