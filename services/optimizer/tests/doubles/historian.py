"""HistorianSource that answers from a function of time (tests). Records each call's token."""

from collections.abc import Callable
from datetime import datetime, timedelta

from optimizer.schemas.backend_ot import (
    BackendOtSite,
    PointTimeseries,
    TimeseriesReading,
    TimeseriesResponse,
)
from optimizer.utils.exceptions import BackendOtRefusedError


class FakeHistorian:
    def __init__(
        self,
        value_at: Callable[[int, datetime], float | None],
        unit: str = "kW",
        timezone: str = "UTC",
        spacing: timedelta = timedelta(minutes=5),
        required_token: str | None = None,
    ) -> None:
        self._value_at = value_at  # (point id, time) -> reading, None = no reading
        self._unit = unit
        self._timezone = timezone
        self._spacing = spacing
        self._required_token = required_token
        self.tokens: list[str | None] = []

    def _check(self, access_token: str | None) -> None:
        self.tokens.append(access_token)
        if self._required_token is not None and access_token != self._required_token:
            raise BackendOtRefusedError("backend-ot refused the request (401)")

    async def get_site(self, site_id: int, access_token: str | None) -> BackendOtSite | None:
        self._check(access_token)
        return BackendOtSite(site_id=site_id, name=f"Site {site_id}", timezone=self._timezone)

    async def timeseries(
        self,
        site_id: int,
        device_id: int,
        point_id: int,
        start: datetime,
        end: datetime,
        max_points: int,
        access_token: str | None,
    ) -> TimeseriesResponse:
        self._check(access_token)
        readings: list[TimeseriesReading] = []
        moment = start
        while moment < end:
            value = self._value_at(point_id, moment)
            if value is not None:
                readings.append(TimeseriesReading(time=moment, value=value))
            moment += self._spacing
        series = PointTimeseries(
            id=point_id, name=f"point {point_id}", unit=self._unit, timeseries=readings
        )
        return TimeseriesResponse(readings={str(point_id): series})
