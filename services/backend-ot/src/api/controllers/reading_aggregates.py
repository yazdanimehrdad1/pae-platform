"""Heatmap and histogram of measured points (GET /api/device-point-readings/heatmap|histogram/site/...):
looks the points up on the site, checks they can be aggregated, and aggregates their stored readings
(helpers.reads.aggregate_readings)."""

from datetime import datetime, timedelta

import db.devices as devices_db
import db.sites as sites_db
from helpers.reads.aggregate_readings import (
    aggregate_problem,
    bucket_counts,
    histogram_bounds,
    hourly_averages,
    stored_source,
    value_range,
)
from schemas.api_models import (
    DevicePointResponse,
    HeatmapResponse,
    HistogramPointCounts,
    HistogramResponse,
    SiteResponse,
)
from utils.exceptions import NotFoundError, ValidationError

# The longest window aggregated in one request (3M is the longest time_range).
MAX_AGGREGATE_WINDOW = timedelta(days=400)


async def _site(site_id: int) -> SiteResponse:
    site = await sites_db.get_site_by_id(site_id)
    if site is None:
        raise NotFoundError(f"Site with id {site_id} not found")
    return site


async def _measured_points(site_id: int, point_ids: list[int]) -> list[DevicePointResponse]:
    """The points, in the order given; each must be a measured point of the site."""
    devices = await devices_db.get_all_devices(site_id)
    by_id = {
        point.id: point
        for device in devices
        for point in device.points.standardized + device.points.native + device.points.virtual
    }
    missing = [point_id for point_id in point_ids if point_id not in by_id]
    if missing:
        raise NotFoundError(f"Points {missing} not found in site {site_id}")
    points = [by_id[point_id] for point_id in point_ids]
    problems = [problem for point in points if (problem := aggregate_problem(point)) is not None]
    if problems:
        raise ValidationError("; ".join(problems))
    return points


def _check_window(start_time: datetime, end_time: datetime) -> None:
    if end_time - start_time > MAX_AGGREGATE_WINDOW:
        raise ValidationError(f"the window must be at most {MAX_AGGREGATE_WINDOW.days} days")


async def get_heatmap(
    site_id: int, point_id: int, start_time: datetime, end_time: datetime, tz: str | None
) -> HeatmapResponse:
    """The point's average per local hour; `tz` defaults to the site's time zone."""
    site = await _site(site_id)
    _check_window(start_time, end_time)
    (point,) = await _measured_points(site_id, [point_id])
    zone = tz or site.timezone
    cells = await hourly_averages(stored_source(point), start_time, end_time, zone)
    return HeatmapResponse(
        site_id=site_id, point_id=point_id, tz=zone, start_time=start_time, end_time=end_time, cells=cells
    )


async def get_histogram(
    site_id: int,
    point_ids: list[int],
    start_time: datetime,
    end_time: datetime,
    bins: int,
    low: float | None,
    high: float | None,
) -> HistogramResponse:
    """Each point's readings per bucket; all points share the buckets (low..high, or the lowest
    and highest reading of all of them)."""
    await _site(site_id)
    _check_window(start_time, end_time)
    sources = [stored_source(point) for point in await _measured_points(site_id, point_ids)]
    ranges = [await value_range(source, start_time, end_time) for source in sources] if low is None or high is None else []
    bounds = histogram_bounds(ranges, low, high)
    response = HistogramResponse(site_id=site_id, start_time=start_time, end_time=end_time, bins=bins)
    if bounds is None:  # no readings at all
        response.points = [
            HistogramPointCounts(point_id=point_id, counts=[0] * bins, total=0) for point_id in point_ids
        ]
        return response
    response.min, response.max = bounds
    response.bin_width = (bounds[1] - bounds[0]) / bins
    for point_id, source in zip(point_ids, sources, strict=True):
        counts = await bucket_counts(source, start_time, end_time, bounds[0], bounds[1], bins)
        response.points.append(HistogramPointCounts(
            point_id=point_id, counts=counts.counts, below=counts.below, above=counts.above, total=counts.total,
        ))
    return response
