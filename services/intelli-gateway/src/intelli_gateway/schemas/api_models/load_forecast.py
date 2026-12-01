"""Load forecast request and response bodies (the published contract)."""

from datetime import datetime

from pydantic import BaseModel, Field

from intelli_gateway.schemas.load_forecast import (
    INTERVAL_CONVENTION,
    UNITS,
    LoadForecast,
    LoadRefreshResult,
    LoadSource,
)


class LoadSourceRequest(BaseModel):
    device_id: int = Field(description="backend-ot device id")
    point_id: int = Field(description="A native or virtual power point (W, kW or MW) of it")


class LoadSourceResponse(BaseModel):
    site_id: int
    device_id: int
    point_id: int
    updated_by: str
    updated_at: datetime

    @classmethod
    def of(cls, source: LoadSource) -> "LoadSourceResponse":
        return cls.model_validate(source.model_dump())


class LoadForecastIntervalResponse(BaseModel):
    interval_start: datetime
    interval_end: datetime
    load_kw: float = Field(description="Mean site load over the interval")
    days_used: int = Field(description="How many past days were averaged")


class LoadForecastResponse(BaseModel):
    site_id: int
    method: str = Field(description="similar_day: mean of the same slot on recent like days")
    issued_at: datetime
    resolution_minutes: int
    interval_convention: str = INTERVAL_CONVENTION
    units: dict[str, str] = Field(default_factory=lambda: dict(UNITS))
    intervals: list[LoadForecastIntervalResponse]

    @classmethod
    def of(cls, forecast: LoadForecast) -> "LoadForecastResponse":
        return cls(
            site_id=forecast.site_id,
            method=forecast.method,
            issued_at=forecast.issued_at,
            resolution_minutes=forecast.resolution_minutes,
            intervals=[
                LoadForecastIntervalResponse(
                    interval_start=interval.interval_start,
                    interval_end=interval.interval_end,
                    load_kw=interval.load_kw,
                    days_used=interval.days_used,
                )
                for interval in forecast.intervals
            ],
        )


class SiteLoadRefreshResponse(BaseModel):
    site_id: int
    ok: bool
    intervals: int
    error: str | None


class LoadRefreshResponse(BaseModel):
    started_at: datetime
    finished_at: datetime
    sites: list[SiteLoadRefreshResponse]

    @classmethod
    def of(cls, result: LoadRefreshResult) -> "LoadRefreshResponse":
        return cls.model_validate(result.model_dump())
