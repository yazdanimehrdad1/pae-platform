"""Readings of a site's points (backend-ot's historian in production, a fake in tests)."""

from datetime import datetime
from typing import Protocol

from optimizer.schemas.backend_ot import BackendOtSite, TimeseriesResponse


class HistorianSource(Protocol):
    async def get_site(self, site_id: int, access_token: str | None) -> BackendOtSite | None: ...

    async def timeseries(
        self,
        site_id: int,
        device_id: int,
        point_id: int,
        start: datetime,
        end: datetime,
        max_points: int,
        access_token: str | None,
    ) -> TimeseriesResponse: ...
