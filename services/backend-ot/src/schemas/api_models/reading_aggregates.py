"""Aggregates of stored readings over a time window, computed by backend-ot from every reading (not
from plot values): a point's hourly averages (a heatmap) and how readings spread over equal buckets
(a histogram). Used by dashboards' heatmap and histogram panels."""

from datetime import date, datetime

from pydantic import BaseModel, Field


class HeatmapCell(BaseModel):
    """The average of one hour's readings, in the requested time zone."""

    day: date = Field(..., description="Local date")
    hour: int = Field(..., ge=0, le=23, description="Local hour of day (0-23)")
    avg: float
    count: int = Field(..., description="Readings averaged")


class HeatmapResponse(BaseModel):
    site_id: int
    point_id: int
    tz: str = Field(..., description="The time zone days and hours are in")
    start_time: datetime
    end_time: datetime
    cells: list[HeatmapCell] = Field(default_factory=list, description="Hours with readings, oldest first")


class HistogramPointCounts(BaseModel):
    """One point's readings per bucket, plus those outside min..max."""

    point_id: int
    counts: list[int] = Field(..., description="Readings per bucket, lowest bucket first")
    below: int = Field(0, description="Readings below min")
    above: int = Field(0, description="Readings above max")
    total: int = Field(..., description="All readings in the window")


class HistogramResponse(BaseModel):
    site_id: int
    start_time: datetime
    end_time: datetime
    bins: int
    min: float | None = Field(None, description="Lower edge of the first bucket; null when there are no readings")
    max: float | None = Field(None, description="Upper edge of the last bucket; null when there are no readings")
    bin_width: float | None = None
    points: list[HistogramPointCounts] = Field(default_factory=list)
