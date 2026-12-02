"""Load forecast shapes. The forecast is the site's total load, built from the history of one
point the site admin picks (a meter's power point or a virtual point that sums or flips meters).

Conventions (same as the PV forecast):
- Times are timezone-aware and UTC. An interval is [interval_start, interval_end).
- Every value is the mean over its interval, in kW (consumption positive).
"""

from datetime import UTC, datetime
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

UNITS: dict[str, str] = {"load_kw": "kW"}
INTERVAL_CONVENTION = "mean over [interval_start, interval_end); times UTC"
METHOD_SIMILAR_DAY = "similar_day"


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC)


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class _Interval(_Frozen):
    interval_start: AwareDatetime
    interval_end: AwareDatetime

    @field_validator("interval_start", "interval_end")
    @classmethod
    def _to_utc(cls, moment: datetime) -> datetime:
        return _utc(moment)

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.interval_end <= self.interval_start:
            raise ValueError("interval_end must be after interval_start")
        return self


# --- configuration ---------------------------------------------------------------------------


class LoadSource(_Frozen):
    """The point whose history the site's load forecast is built from (one per site)."""

    site_id: int
    device_id: int  # backend-ot device id
    point_id: int  # backend-ot point id: a native or virtual point of that device
    updated_by: str
    updated_at: AwareDatetime


class LoadPointInfo(_Frozen):
    """What backend-ot says about a candidate source point."""

    device_name: str
    point_name: str
    unit: str | None
    # Multiply a reading by this to get kW; None when the unit isn't a power unit (W, kW, MW).
    kw_factor: float | None


# --- history and forecast --------------------------------------------------------------------


class LoadSample(_Interval):
    """Measured load: the mean over one 15-minute interval."""

    load_kw: float


class LoadInterval(_Interval):
    load_kw: float
    days_used: int = Field(ge=1, description="How many past days were averaged")


class LoadForecast(_Frozen):
    site_id: int
    method: str = METHOD_SIMILAR_DAY
    issued_at: AwareDatetime
    resolution_minutes: int = Field(gt=0)
    intervals: tuple[LoadInterval, ...]

    @field_validator("issued_at")
    @classmethod
    def _to_utc(cls, moment: datetime) -> datetime:
        return _utc(moment)


# --- refresh results -------------------------------------------------------------------------


class SiteLoadRefreshResult(_Frozen):
    site_id: int
    ok: bool
    intervals: int = 0
    error: str | None = None


class LoadRefreshResult(_Frozen):
    started_at: AwareDatetime
    finished_at: AwareDatetime
    sites: tuple[SiteLoadRefreshResult, ...]
