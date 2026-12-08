"""Aggregates of a point's stored readings over a window, computed in Postgres from every reading
(not from plot values, which keep only each slice's first, last, lowest and highest and so skew
averages and counts): hourly averages in a time zone (a heatmap) and counts per bucket (a histogram).

Only a measured point can be aggregated: one whose readings are stored. That is a NATIVE point, an
unlinked STANDARDIZED point, a profile-owned VIRTUAL point (stored by its job), or a linked
STANDARDIZED point (its source's readings x its scale_factor). Other VIRTUAL points are computed on
read, and status points (enum, bitfield, bool) have states, not magnitudes.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, Float, case, cast, literal, select, text
from sqlalchemy import func as sql_func

from db.session import get_session
from helpers.sampling.plot_values import is_discrete
from schemas.api_models import DevicePointResponse, HeatmapCell
from schemas.db_models.orm_models import DevicePointsReading


@dataclass(frozen=True)
class StoredSource:
    """Where a measured point's readings are stored, and the factor its values are those x."""

    stored_point_id: int
    scale: float


@dataclass(frozen=True)
class ValueRange:
    """The lowest and highest (scaled) reading of a point in a window, and how many there are."""

    low: float | None
    high: float | None
    count: int


@dataclass(frozen=True)
class BucketCounts:
    counts: list[int]
    below: int
    above: int
    total: int


def aggregate_problem(point: DevicePointResponse) -> str | None:
    """Why the point's readings can't be aggregated; None if they can."""
    if is_discrete(point.data_type):
        return f'point "{point.name}" is a status point ({point.data_type}): pick a measured value'
    if point.category == "VIRTUAL" and point.profile_point_key is None:
        return f'point "{point.name}" is computed on read, not stored: pick a measured point'
    return None


def stored_source(point: DevicePointResponse) -> StoredSource:
    """Where the readings of a measured point (see aggregate_problem) are stored."""
    if point.category == "STANDARDIZED" and point.source_point_id is not None:
        scale = point.scale_factor if point.scale_factor is not None else 1.0
        return StoredSource(stored_point_id=point.source_point_id, scale=scale)
    return StoredSource(stored_point_id=point.id, scale=1.0)


def _window(source: StoredSource, start_time: datetime, end_time: datetime) -> list[ColumnElement[bool]]:
    return [
        DevicePointsReading.device_point_id == source.stored_point_id,
        DevicePointsReading.timestamp >= start_time,
        DevicePointsReading.timestamp <= end_time,
        DevicePointsReading.derived_value.is_not(None),
    ]


def _scaled(source: StoredSource) -> ColumnElement[float | None]:
    return DevicePointsReading.derived_value * cast(literal(source.scale), Float)


async def hourly_averages(
    source: StoredSource, start_time: datetime, end_time: datetime, tz: str
) -> list[HeatmapCell]:
    """The average of each local hour (in `tz`) that has readings, oldest first."""
    local_hour = sql_func.date_trunc("hour", sql_func.timezone(tz, DevicePointsReading.timestamp))
    # Grouped by position: the time zone is a bound parameter, and Postgres doesn't see two
    # copies of the expression with separate parameters as the same expression.
    statement = (
        select(local_hour, sql_func.avg(_scaled(source)), sql_func.count())
        .where(*_window(source, start_time, end_time))
        .group_by(text("1"))
        .order_by(text("1"))
    )
    async with get_session() as session:
        rows = (await session.execute(statement)).all()
    return [
        HeatmapCell(day=hour.date(), hour=hour.hour, avg=float(average), count=int(count))
        for hour, average, count in rows
    ]


async def value_range(source: StoredSource, start_time: datetime, end_time: datetime) -> ValueRange:
    scaled = _scaled(source)
    statement = select(sql_func.min(scaled), sql_func.max(scaled), sql_func.count()).where(
        *_window(source, start_time, end_time)
    )
    async with get_session() as session:
        low, high, count = (await session.execute(statement)).one()
    return ValueRange(
        low=float(low) if low is not None else None,
        high=float(high) if high is not None else None,
        count=int(count),
    )


async def bucket_counts(
    source: StoredSource,
    start_time: datetime,
    end_time: datetime,
    low: float,
    high: float,
    bins: int,
) -> BucketCounts:
    """Readings per equal bucket of low..high (the last bucket includes high), and those outside."""
    scaled = _scaled(source)
    low_value, high_value = cast(literal(low), Float), cast(literal(high), Float)
    bucket = case(
        (scaled == high_value, bins),  # width_bucket puts high itself above the last bucket
        else_=sql_func.width_bucket(scaled, low_value, high_value, bins),
    )
    statement = (
        select(bucket, sql_func.count())
        .where(*_window(source, start_time, end_time))
        .group_by(text("1"))
    )
    async with get_session() as session:
        rows = (await session.execute(statement)).all()
    return counts_from_buckets({int(index): int(count) for index, count in rows}, bins)


def counts_from_buckets(count_by_bucket: dict[int, int], bins: int) -> BucketCounts:
    """width_bucket's result (0: below, 1..bins, bins + 1: above) as per-bucket counts."""
    return BucketCounts(
        counts=[count_by_bucket.get(index, 0) for index in range(1, bins + 1)],
        below=count_by_bucket.get(0, 0),
        above=count_by_bucket.get(bins + 1, 0),
        total=sum(count_by_bucket.values()),
    )


def histogram_bounds(
    ranges: list[ValueRange], low: float | None, high: float | None
) -> tuple[float, float] | None:
    """The buckets' edges: the given ones, else the lowest and highest reading of all points.
    None when an edge is needed and there are no readings. A single value gets a 1-wide range."""
    lows = [value.low for value in ranges if value.low is not None]
    highs = [value.high for value in ranges if value.high is not None]
    if low is None:
        if not lows:
            return None
        low = min(lows)
    if high is None:
        if not highs:
            return None
        high = max(highs)
    if low >= high:
        return low - 0.5, low + 0.5
    return low, high
