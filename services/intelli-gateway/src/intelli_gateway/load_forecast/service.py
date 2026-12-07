"""LoadForecastService: the load forecast facade, and the only thing API routers and tools call.

It depends on Protocols only: a LoadHistorySource (backend-ot) and a LoadForecastRepository.
Each site's source point is chosen by its admin; sites without one aren't forecast."""

import logging
import math
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from intelli_gateway.interfaces.load_forecast_repository import LoadForecastRepository
from intelli_gateway.interfaces.load_history_source import LoadHistorySource
from intelli_gateway.load_forecast.similar_day import SLOT, ProfileSettings, build_profile
from intelli_gateway.schemas.load_forecast import (
    LoadForecast,
    LoadInterval,
    LoadRefreshResult,
    LoadSource,
    SiteLoadRefreshResult,
)
from intelli_gateway.utils.exceptions import (
    ConfigurationError,
    InvalidRequestError,
    NotFoundError,
)

logger = logging.getLogger(__name__)

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
RESOLUTION_MINUTES = 15
# The as-forecast read spans at most this (a 7-day history plus the 72-hour horizon fits).
MAX_AS_FORECAST_WINDOW = timedelta(days=11)


@dataclass(frozen=True)
class LoadForecastSettings:
    enabled: bool
    horizon_hours: int
    lookback_days: int
    weekday_days: int
    weekend_days: int
    retention_days: int


class LoadForecastService:
    def __init__(
        self,
        history: LoadHistorySource,
        repository: LoadForecastRepository,
        settings: LoadForecastSettings,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._history = history
        self._repository = repository
        self._settings = settings
        self._clock = clock

    # --- source point ----------------------------------------------------------------------

    async def get_source(self, site_id: int) -> LoadSource:
        source = await self._repository.get_source(site_id)
        if source is None:
            raise NotFoundError(f"site {site_id} has no load forecast source")
        return source

    async def set_source(
        self, site_id: int, device_id: int, point_id: int, user_id: str
    ) -> LoadSource:
        """Choose the point the site's load is read from (a power point in W, kW or MW), then
        forecast the site right away."""
        info = await self._history.point(site_id, device_id, point_id)
        if info is None:
            raise NotFoundError(
                f"point {point_id} is not a native or virtual point of device {device_id} "
                f"in site {site_id}"
            )
        if info.kw_factor is None:
            raise InvalidRequestError(
                f"{info.device_name}.{info.point_name} is in {info.unit or 'no unit'}; "
                "the load source must be a power point (W, kW or MW)"
            )
        source = LoadSource(
            site_id=site_id,
            device_id=device_id,
            point_id=point_id,
            updated_by=user_id,
            updated_at=self._clock(),
        )
        await self._repository.set_source(source)
        if self._settings.enabled:
            await self._refresh_site(source)
        return source

    async def delete_source(self, site_id: int) -> None:
        """Stop forecasting the site; its stored forecasts go too."""
        if not await self._repository.delete_source(site_id):
            raise NotFoundError(f"site {site_id} has no load forecast source")

    # --- refresh ---------------------------------------------------------------------------

    async def refresh(self, site_id: int | None = None) -> LoadRefreshResult:
        """Forecast one site or every site with a source, then drop runs past retention."""
        if not self._settings.enabled:
            raise ConfigurationError(
                "the load forecast is disabled (LOAD_FORECAST_ENABLED=false)",
                public_message="The load forecast is turned off on this server.",
            )
        started_at = self._clock()
        if site_id is None:
            sources = await self._repository.list_sources()
        else:
            sources = [await self.get_source(site_id)]
        results = [await self._refresh_site(source) for source in sources]
        cutoff = self._clock() - timedelta(days=self._settings.retention_days)
        dropped = await self._repository.delete_issued_before(cutoff)
        if dropped:
            logger.info("load_forecast_retention", extra={"fields": {"runs_deleted": dropped}})
        return LoadRefreshResult(
            started_at=started_at, finished_at=self._clock(), sites=tuple(results)
        )

    async def _refresh_site(self, source: LoadSource) -> SiteLoadRefreshResult:
        site_id = source.site_id
        try:
            forecast = await self._forecast(source)
        except Exception as error:  # one site's failure must not stop the others
            message = str(error) or type(error).__name__
            logger.warning(
                "load_forecast_failed", extra={"fields": {"site_id": site_id, "error": message}}
            )
            return SiteLoadRefreshResult(site_id=site_id, ok=False, error=message)
        await self._repository.save(forecast)
        logger.info(
            "load_forecast_refreshed",
            extra={"fields": {"site_id": site_id, "intervals": len(forecast.intervals)}},
        )
        return SiteLoadRefreshResult(site_id=site_id, ok=True, intervals=len(forecast.intervals))

    async def _forecast(self, source: LoadSource) -> LoadForecast:
        name = await self._history.site_timezone(source.site_id)
        if name is None:
            raise NotFoundError(f"site {source.site_id} not found in backend-ot")
        try:
            timezone = ZoneInfo(name)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise InvalidRequestError(f"unknown site timezone {name!r}") from error
        issued_at = self._clock()
        start = floor_to_slot(issued_at)
        end = start + timedelta(hours=self._settings.horizon_hours)
        history = await self._history.history(
            source.site_id,
            source.device_id,
            source.point_id,
            start - timedelta(days=self._settings.lookback_days),
            start,
        )
        # Option 3: fetch the forecast temperature (Open-Meteo) here and pass it to build_profile.
        intervals = build_profile(
            history,
            start,
            end,
            timezone,
            ProfileSettings(
                weekday_days=self._settings.weekday_days,
                weekend_days=self._settings.weekend_days,
            ),
        )
        if not intervals:
            raise NotFoundError(
                "not enough history: the source point needs at least one fully measured day"
            )
        return LoadForecast(
            site_id=source.site_id,
            issued_at=issued_at,
            resolution_minutes=RESOLUTION_MINUTES,
            intervals=tuple(intervals),
        )

    # --- reads -----------------------------------------------------------------------------

    async def get_as_forecast(
        self,
        site_id: int,
        start: datetime,
        end: datetime,
        resolution_minutes: int | None = None,
    ) -> LoadForecast:
        """One continuous series over [start, end): each interval as forecast just before it
        began. resolution_minutes (a multiple of 15) averages it into coarser intervals."""
        if start.tzinfo is None or end.tzinfo is None:
            raise InvalidRequestError("start and end must carry a timezone offset")
        if end <= start:
            raise InvalidRequestError("end must be after start")
        if end - start > MAX_AS_FORECAST_WINDOW:
            raise InvalidRequestError(
                f"the window may span at most {MAX_AS_FORECAST_WINDOW.days} days"
            )
        forecast = await self._repository.as_forecast(site_id, start, end)
        if forecast is None:
            raise NotFoundError(f"no load forecast stored for site {site_id} in that window")
        return resample(forecast, resolution_minutes or forecast.resolution_minutes)

    async def aclose(self) -> None:
        await self._history.aclose()
        await self._repository.aclose()


# --- pure helpers -------------------------------------------------------------------------


def floor_to_slot(moment: datetime) -> datetime:
    return EPOCH + math.floor((moment - EPOCH) / SLOT) * SLOT


def resample(forecast: LoadForecast, resolution_minutes: int) -> LoadForecast:
    """Coarser intervals aligned to the UTC clock: each the mean of the intervals in it."""
    stored = forecast.resolution_minutes
    if resolution_minutes == stored:
        return forecast
    if resolution_minutes < stored or resolution_minutes % stored:
        raise InvalidRequestError(
            f"resolution must be a whole multiple of the stored {stored} minutes"
        )
    step = timedelta(minutes=resolution_minutes)
    buckets: defaultdict[datetime, list[LoadInterval]] = defaultdict(list)
    for interval in forecast.intervals:
        buckets[EPOCH + math.floor((interval.interval_start - EPOCH) / step) * step].append(
            interval
        )
    intervals = tuple(
        LoadInterval(
            interval_start=bucket_start,
            interval_end=bucket_start + step,
            load_kw=sum(member.load_kw for member in members) / len(members),
            days_used=min(member.days_used for member in members),
        )
        for bucket_start, members in sorted(buckets.items())
    )
    return forecast.model_copy(
        update={"resolution_minutes": resolution_minutes, "intervals": intervals}
    )
