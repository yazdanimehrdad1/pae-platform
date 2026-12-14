"""A Historian export (POST /api/historian-exports/site/{site_id}): the readings of each trend's
points over a window, one CSV per trend (helpers.reads.historian_export), several in one zip.

Every reading is exported, not plot values: stored points from device_points_readings, linked and
virtual points as the timeseries endpoint returns them. One export reads at most
HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT readings in all; a bigger one is refused (400) before any file is built.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import db.devices as devices_db
import db.sites as sites_db
from constants.historian import HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT
from helpers.common.date_time import resolve_time_range
from helpers.reads.device_points_readings import get_timeseries_by_point_ids
from helpers.reads.historian_export import export_file_name, point_header, trend_csv, zip_files
from schemas.api_models import HistorianExportRequest, SiteResponse
from schemas.internal_models import ExportColumn, ExportDownload, ExportFile
from utils.exceptions import NotFoundError, ValidationError


async def _site(site_id: int) -> SiteResponse:
    site = await sites_db.get_site_by_id(site_id)
    if site is None:
        raise NotFoundError(f"Site with id {site_id} not found")
    return site


async def _point_headers(site_id: int, point_ids: list[int]) -> dict[int, str]:
    """Each requested point's column header; a point not on the site (or deleted) is 404."""
    headers = {
        point.id: point_header(device.name, point.name, point.unit)
        for device in await devices_db.get_all_devices(site_id)
        for point in device.points.standardized + device.points.native + device.points.virtual
    }
    missing = sorted({point_id for point_id in point_ids if point_id not in headers})
    if missing:
        raise NotFoundError(f"Points {missing} not found in site {site_id}")
    return headers


async def _readings_by_point(
    site_id: int, point_ids: list[int], start_time: datetime, end_time: datetime
) -> dict[int, dict[datetime, float | None]]:
    """Every reading of each point in the window, refused once they pass HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT."""
    values_by_point: dict[int, dict[datetime, float | None]] = {}
    remaining = HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT
    for point_id in point_ids:
        readings = await get_timeseries_by_point_ids(
            [point_id],
            site_id=site_id,
            start_time=start_time,
            end_time=end_time,
            limit=remaining + 1,
        )
        if len(readings) > remaining:
            raise ValidationError(
                f"The export has more than {HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT:,} readings: "
                "pick a shorter window or fewer points"
            )
        remaining -= len(readings)
        values_by_point[point_id] = {
            reading.timestamp: reading.derived_value
            for reading in readings
            if reading.timestamp is not None
        }
    return values_by_point


async def export_historian(site_id: int, request: HistorianExportRequest) -> ExportDownload:
    site = await _site(site_id)
    if request.time_range is not None:
        start_time, end_time = resolve_time_range(request.time_range)
    else:
        assert (
            request.start_time is not None and request.end_time is not None
        )  # the model checks it
        start_time, end_time = request.start_time, request.end_time
    zone = ZoneInfo(request.tz or site.timezone)

    trend_point_ids = [list(dict.fromkeys(trend.point_ids)) for trend in request.trends]
    all_point_ids = list(dict.fromkeys(point_id for ids in trend_point_ids for point_id in ids))
    headers = await _point_headers(site_id, all_point_ids)
    values_by_point = await _readings_by_point(site_id, all_point_ids, start_time, end_time)

    local_start = start_time.astimezone(zone)
    files = [
        ExportFile(
            name=export_file_name(site.name, trend.name, local_start, "csv"),
            content=trend_csv(
                [
                    ExportColumn(header=headers[point_id], values=values_by_point[point_id])
                    for point_id in point_ids
                ],
                zone,
            ),
        )
        for trend, point_ids in zip(request.trends, trend_point_ids, strict=True)
    ]
    if len(files) == 1:
        (file,) = files
        return ExportDownload(
            name=file.name, media_type="text/csv; charset=utf-8", body=file.content.encode("utf-8")
        )
    numbered = [
        ExportFile(name=f"{index:02d}-{file.name}", content=file.content)
        for index, file in enumerate(files, start=1)
    ]
    return ExportDownload(
        name=export_file_name(site.name, "historian", local_start, "zip"),
        media_type="application/zip",
        body=zip_files(numbered),
    )
