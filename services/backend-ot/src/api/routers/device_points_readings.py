"""Device point readings endpoints — query timeseries by device_point_id."""

from datetime import datetime
from typing import cast
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from api.auth import authorize
from api.controllers.reading_aggregates import get_heatmap, get_histogram
from constants.dashboards import (
    DASHBOARD_MAX_HISTOGRAM_BINS,
    DASHBOARD_MAX_HISTOGRAM_TARGETS,
    DASHBOARD_MIN_HISTOGRAM_BINS,
)
from constants.historian import (
    HISTORIAN_MAX_READINGS_PER_POINT,
    HISTORIAN_PLOT_MAX_POINTS,
    HISTORIAN_PLOT_MIN_POINTS,
)
from helpers.common.date_time import TimeRange, resolve_time_range
from helpers.reads.calculate_reads import translate_bitfield_to_named_map, translate_reading
from helpers.reads.device_points_readings import (
    get_latest_readings_by_point_ids,
    get_timeseries_by_point_ids,
)
from helpers.reads.query_params import (
    TZ_QUERY,
    in_display_tz,
    normalize_bound,
    parse_point_ids,
    resolve_display_tz,
)
from helpers.sampling import MAX_POINTS_DESCRIPTION
from logger import get_logger
from schemas.api_models import (
    HeatmapResponse,
    HistogramResponse,
    LatestMeta,
    LatestResponse,
    PointLatest,
    PointTimeseries,
    TimeseriesMeta,
    TimeseriesPoint,
    TimeseriesResponse,
)
from utils.exceptions import AppError

router = APIRouter(
    prefix="/device-point-readings", tags=["device-point-readings"],
    dependencies=[Depends(authorize())],
)
logger = get_logger(__name__)

_START_DESCRIPTION = (
    "Start time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range."
)
_END_DESCRIPTION = "End time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range."
_TIME_RANGE_DESCRIPTION = (
    "Relative time window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. Cannot be combined with start_time/end_time."
)


# --- Endpoints ---

@router.get("/site/{site_id}/device/{device_id}/latest", response_model=LatestResponse, response_model_exclude_none=True)
async def get_latest_readings(
    site_id: int,
    device_id: int,
    point_ids: str | None = Query(None, description="Comma-separated device_point_ids (e.g. '1,2,3'). If omitted, returns all points for the device."),
    translate: bool = Query(False, description="Translate enum/bitfield values to human-readable form"),
    tz: str | None = TZ_QUERY,
):
    """Get the latest reading for each requested device point, keyed by device_point_id."""
    ids = parse_point_ids(point_ids)
    display_tz = resolve_display_tz(tz)

    try:
        latest_readings = await get_latest_readings_by_point_ids(ids, site_id=site_id, device_id=device_id)
    except Exception as e:
        logger.error("get_latest_readings failed site=%s device=%s point_ids=%s: %s", site_id, device_id, ids, e, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve readings") from e

    readings = {
        str(reading.device_point_id): PointLatest.model_validate({
            **reading.model_dump(),
            "timestamp": in_display_tz(reading.timestamp, display_tz),
            "translated_value": translate_reading(
                reading.derived_value,
                reading.bitfield_detail,
                reading.enum_detail,
            ) if translate else None,
        })
        for reading in latest_readings
    }
    return LatestResponse(
        meta=LatestMeta(
            site_id=site_id,
            device_id=device_id,
            point_ids=ids or None,
            total_count=len(readings),
        ),
        readings=readings,
    )


@router.get("/timeseries/site/{site_id}/device/{device_id}", response_model=TimeseriesResponse, response_model_exclude_none=True)
async def get_timeseries_readings(
    site_id: int,
    device_id: int,
    point_ids: str | None = Query(None, description="Comma-separated device_point_ids (e.g. '1,2,3'). If omitted, returns all points for the device."),
    start_time: datetime | None = Query(None, description="Start time in ISO format. Must carry a UTC offset (e.g. '2025-01-18T08:00:00Z' or '2025-01-18T00:00:00-08:00') unless tz is supplied. Cannot be combined with time_range."),
    end_time: datetime | None = Query(None, description="End time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range."),
    time_range: TimeRange | None = Query(None, description="Relative time window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. Cannot be combined with start_time/end_time."),
    limit: int = Query(1000, ge=1, le=HISTORIAN_MAX_READINGS_PER_POINT, description="Maximum readings per point, taking the most recent N (returned newest-first)"),
    max_points: int | None = Query(None, ge=HISTORIAN_PLOT_MIN_POINTS, le=HISTORIAN_PLOT_MAX_POINTS, description=MAX_POINTS_DESCRIPTION),
    translate: bool = Query(False, description="Translate enum/bitfield values to human-readable form"),
    tz: str | None = TZ_QUERY,
):
    """
    Get time-series readings for each requested device point, keyed by device_point_id.
    Each entry contains point metadata and a timeseries array sorted newest-first —
    the most recent reading is always the first element, for any limit or time window.

    Time window — pick one approach:
    - time_range: shorthand token (e.g. '1H', '1D', '1W') resolved relative to UTC now
    - start_time / end_time: ISO timestamps carrying a UTC offset
    - Neither: returns all stored readings up to limit

    Timezones: readings are stored in UTC and returned in UTC by default. A timestamp
    without an offset is rejected rather than guessed — pass tz=<IANA zone> to read
    naive bounds as local wall-clock time and render the response in that zone.
    """
    ids = parse_point_ids(point_ids)
    display_tz = resolve_display_tz(tz)
    start_time, end_time = _resolve_window(time_range, start_time, end_time, display_tz)

    try:
        point_readings = await get_timeseries_by_point_ids(
            ids, site_id=site_id, device_id=device_id,
            start_time=start_time, end_time=end_time, limit=limit, max_points=max_points,
        )
    except Exception as e:
        logger.error("get_timeseries_readings failed site=%s device=%s point_ids=%s: %s", site_id, device_id, ids, e, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve timeseries") from e

    readings: dict[str, PointTimeseries] = {}
    for reading in point_readings:
        key = str(reading.device_point_id)
        if key not in readings:
            series = PointTimeseries.model_validate(reading.model_dump())
            if translate:
                series.enum_map = reading.enum_detail or None
                if reading.bitfield_detail:
                    series.bit_labels = list(
                        translate_bitfield_to_named_map(0.0, reading.bitfield_detail).keys()
                    )
            readings[key] = series
        # Unvalidated: the reading is already typed, and a window holds tens of thousands of them.
        readings[key].timeseries.append(TimeseriesPoint.model_construct(
            # A stored reading always has a timestamp (only the latest-value query leaves it None).
            time=cast(datetime, in_display_tz(reading.timestamp, display_tz)),
            value=reading.derived_value,
            translated_value=translate_reading(
                reading.derived_value,
                reading.bitfield_detail,
                reading.enum_detail,
            ) if translate else None,
        ))
        readings[key].count += 1

    response = TimeseriesResponse(
        meta=TimeseriesMeta(
            site_id=site_id,
            device_id=device_id,
            point_ids=ids or None,
            total_count=len(point_readings),
            start_time=in_display_tz(start_time, display_tz),
            end_time=in_display_tz(end_time, display_tz),
        ),
        readings=readings,
    )
    # Serialized here as FastAPI would (by alias, without None), so it doesn't validate the whole
    # response again first; response_model still documents it.
    return Response(response.model_dump_json(by_alias=True, exclude_none=True), media_type="application/json")


@router.get(
    "/heatmap/site/{site_id}",
    response_model=HeatmapResponse,
    summary="Hourly averages of a measured point, by local day and hour",
)
async def get_heatmap_readings(
    site_id: int,
    point_id: int = Query(..., description="A measured (stored, non-status) point of the site"),
    start_time: datetime | None = Query(None, description=_START_DESCRIPTION),
    end_time: datetime | None = Query(None, description=_END_DESCRIPTION),
    time_range: TimeRange | None = Query(None, description=_TIME_RANGE_DESCRIPTION),
    tz: str | None = Query(None, description="IANA time zone the days and hours are in; default: the site's"),
) -> HeatmapResponse:
    """The average of every reading in each local hour of the window (hours without readings are
    left out), computed from all stored readings, not plot values. A point not on the site is 404;
    a status point (enum, bitfield, bool) or a point computed on read is 400."""
    zone = resolve_display_tz(tz)
    start, end = _required_window(time_range, start_time, end_time, zone)
    try:
        return await get_heatmap(site_id, point_id, start, end, zone.key if zone else None)
    except AppError:
        raise  # answered by the app's AppError handler
    except Exception as e:
        logger.error("get_heatmap_readings failed site=%s point=%s: %s", site_id, point_id, e, exc_info=True)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to compute the heatmap") from e


@router.get(
    "/histogram/site/{site_id}",
    response_model=HistogramResponse,
    summary="How measured points' readings spread over equal buckets",
)
async def get_histogram_readings(
    site_id: int,
    point_ids: str = Query(..., description="Comma-separated measured points of the site (1 to 4)"),
    start_time: datetime | None = Query(None, description=_START_DESCRIPTION),
    end_time: datetime | None = Query(None, description=_END_DESCRIPTION),
    time_range: TimeRange | None = Query(None, description=_TIME_RANGE_DESCRIPTION),
    bins: int = Query(20, ge=DASHBOARD_MIN_HISTOGRAM_BINS, le=DASHBOARD_MAX_HISTOGRAM_BINS, description="Number of equal buckets"),
    min: float | None = Query(None, description="Lower edge of the first bucket; default: the lowest reading"),  # noqa: A002
    max: float | None = Query(None, description="Upper edge of the last bucket; default: the highest reading"),  # noqa: A002
    tz: str | None = TZ_QUERY,
) -> HistogramResponse:
    """Each point's readings in the window counted per bucket (all points share the buckets),
    from all stored readings, not plot values; readings outside min..max are counted as below or
    above. A point not on the site is 404; a status point or one computed on read is 400."""
    ids = parse_point_ids(point_ids)
    if not 1 <= len(ids) <= DASHBOARD_MAX_HISTOGRAM_TARGETS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail=f"give 1 to {DASHBOARD_MAX_HISTOGRAM_TARGETS} point_ids"
        )
    if min is not None and max is not None and min >= max:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="min must be below max")
    start, end = _required_window(time_range, start_time, end_time, resolve_display_tz(tz))
    try:
        return await get_histogram(site_id, ids, start, end, bins, min, max)
    except AppError:
        raise  # answered by the app's AppError handler
    except Exception as e:
        logger.error("get_histogram_readings failed site=%s points=%s: %s", site_id, ids, e, exc_info=True)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to compute the histogram") from e


# --- Helpers ---

def _resolve_window(
    time_range: TimeRange | None,
    start_time: datetime | None,
    end_time: datetime | None,
    display_tz: ZoneInfo | None,
) -> tuple[datetime | None, datetime | None]:
    """The query's window in UTC: time_range ending now, or the given bounds (either may be open)."""
    if time_range and (start_time or end_time):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Use either time_range or start_time/end_time, not both",
        )
    start_time = normalize_bound(start_time, "start_time", display_tz)
    end_time = normalize_bound(end_time, "end_time", display_tz)
    if time_range:
        start_time, end_time = resolve_time_range(time_range)
        logger.info("time_range=%s resolved to start=%s end=%s", time_range, start_time.isoformat(), end_time.isoformat())
    if start_time and end_time and start_time >= end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_time must be before end_time",
        )
    return start_time, end_time


def _required_window(
    time_range: TimeRange | None,
    start_time: datetime | None,
    end_time: datetime | None,
    display_tz: ZoneInfo | None,
) -> tuple[datetime, datetime]:
    """Like _resolve_window, but both bounds are required (an aggregate needs a closed window)."""
    start, end = _resolve_window(time_range, start_time, end_time, display_tz)
    if start is None or end is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail="give time_range, or both start_time and end_time"
        )
    return start, end
