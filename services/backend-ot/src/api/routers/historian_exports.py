"""Historian export: the readings of the Historian's trends over a window, as files to download."""

from typing import Any

from fastapi import APIRouter, Depends, Response

from api.auth import authorize
from api.controllers.historian_exports import export_historian
from api.error_handling import AppErrorRoute
from constants.auth import AUTH_PERMISSION_EXPORT
from constants.historian import HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT
from schemas.api_models import HistorianExportRequest

router = APIRouter(
    prefix="/historian-exports", tags=["historian-exports"], route_class=AppErrorRoute,
    dependencies=[Depends(authorize(AUTH_PERMISSION_EXPORT))],
)

EXPORT_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "content": {
            "text/csv": {"schema": {"type": "string"}},
            "application/zip": {"schema": {"type": "string", "format": "binary"}},
        },
        "description": "One trend: its CSV file. Several: a zip file with one CSV per trend",
    },
    400: {
        "description": f"The export has more than {HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT:,} readings"
    },
    404: {"description": "No such site, or a point not on it"},
}


@router.post(
    "/site/{site_id}",
    response_class=Response,
    responses=EXPORT_RESPONSES,
    summary="Every reading of the given trends' points over a window, as CSV (zipped when several)",
)
async def export_historian_route(site_id: int, request: HistorianExportRequest) -> Response:
    """Each trend becomes one CSV: a timestamp column (in `tz`, default the site's time zone, with
    the UTC offset), then one column per point, one row per time any of its points has a reading.
    A missing or failed reading is an empty cell. Every stored reading is exported, not plot
    values; a computed point's values are computed as the timeseries endpoint does."""
    export = await export_historian(site_id, request)
    return Response(
        content=export.body,
        media_type=export.media_type,
        headers={"Content-Disposition": f'attachment; filename="{export.name}"'},
    )
