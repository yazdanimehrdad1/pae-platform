"""The load forecast's storage: each site's source point and the stored forecasts.
Implementations: Postgres (services/postgres/) and in memory (tests/doubles/load_forecast.py).
Forecast runs behave like the PV ones: saving a run prunes the older runs' rows it supersedes."""

from datetime import datetime
from typing import Protocol

from intelli_gateway.schemas.load_forecast import LoadForecast, LoadSource


class LoadForecastRepository(Protocol):
    async def get_source(self, site_id: int) -> LoadSource | None: ...

    async def list_sources(self) -> list[LoadSource]: ...

    async def set_source(self, source: LoadSource) -> None:
        """Create or replace the site's source."""
        ...

    async def delete_source(self, site_id: int) -> bool:
        """Delete the site's source and its forecasts; False if it had no source."""
        ...

    async def save(self, forecast: LoadForecast) -> None:
        """Store the run, and delete the older runs' intervals starting at or after its issue
        time, plus runs left without intervals."""
        ...

    async def as_forecast(
        self, site_id: int, start: datetime, end: datetime
    ) -> LoadForecast | None:
        """Intervals starting in [start, end), each from the newest run issued at or before its
        start. None when no run covers the window."""
        ...

    async def delete_issued_before(self, cutoff: datetime) -> int:
        """Retention: drop runs issued before the cutoff; returns how many."""
        ...

    async def aclose(self) -> None: ...
