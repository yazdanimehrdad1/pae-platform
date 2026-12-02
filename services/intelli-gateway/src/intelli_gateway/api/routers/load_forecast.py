"""Load forecast endpoints. Thin: check access, call LoadForecastService, serialize."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Response

from intelli_gateway.api.dependencies import (
    get_load_forecast_service,
    get_request_context,
    require_role,
    require_site_access,
)
from intelli_gateway.load_forecast.service import LoadForecastService
from intelli_gateway.schemas.api_models.load_forecast import (
    LoadForecastResponse,
    LoadRefreshResponse,
    LoadSourceRequest,
    LoadSourceResponse,
)
from intelli_gateway.schemas.api_models.responses import ErrorResponse
from intelli_gateway.schemas.context import RequestContext

router = APIRouter(prefix="/v1", tags=["load-forecast"])

ADMIN_ROLE = "admin"


@router.get(
    "/sites/{site_id}/load-forecast/source",
    response_model=LoadSourceResponse,
    summary="The point the site's load forecast is built from",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse, "description": "No source chosen"},
    },
)
async def get_load_source(
    site_id: int,
    ctx: RequestContext = Depends(get_request_context),
    service: LoadForecastService = Depends(get_load_forecast_service),
) -> LoadSourceResponse:
    require_site_access(ctx, site_id)
    return LoadSourceResponse.of(await service.get_source(site_id))


@router.put(
    "/sites/{site_id}/load-forecast/source",
    response_model=LoadSourceResponse,
    summary="Choose the point the site's load is read from (admin); forecasts it right away",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse, "description": "No such point on that device"},
        422: {"model": ErrorResponse, "description": "Not a power point (W, kW or MW)"},
    },
)
async def put_load_source(
    site_id: int,
    body: LoadSourceRequest,
    ctx: RequestContext = Depends(get_request_context),
    service: LoadForecastService = Depends(get_load_forecast_service),
) -> LoadSourceResponse:
    require_role(ctx, ADMIN_ROLE)
    require_site_access(ctx, site_id)
    source = await service.set_source(site_id, body.device_id, body.point_id, ctx.user_id)
    return LoadSourceResponse.of(source)


@router.delete(
    "/sites/{site_id}/load-forecast/source",
    status_code=204,
    response_class=Response,
    summary="Stop forecasting the site's load (admin); its stored forecasts go too",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def delete_load_source(
    site_id: int,
    ctx: RequestContext = Depends(get_request_context),
    service: LoadForecastService = Depends(get_load_forecast_service),
) -> Response:
    require_role(ctx, ADMIN_ROLE)
    require_site_access(ctx, site_id)
    await service.delete_source(site_id)
    return Response(status_code=204)


@router.post(
    "/load-forecast/refresh",
    response_model=LoadRefreshResponse,
    summary="Rebuild load forecasts now (admin)",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def refresh_load_forecast(
    site_id: int | None = Query(None, description="One site; omit for every site with a source"),
    ctx: RequestContext = Depends(get_request_context),
    service: LoadForecastService = Depends(get_load_forecast_service),
) -> LoadRefreshResponse:
    require_role(ctx, ADMIN_ROLE)
    if site_id is not None:
        require_site_access(ctx, site_id)
    return LoadRefreshResponse.of(await service.refresh(site_id))


@router.get(
    "/sites/{site_id}/load-forecast/series",
    response_model=LoadForecastResponse,
    summary="The site load forecast over a window (past: as forecast then)",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse, "description": "No load forecast stored for the window"},
        422: {"model": ErrorResponse},
    },
)
async def get_load_forecast_series(
    site_id: int,
    start: datetime = Query(..., description="ISO 8601 with offset"),
    end: datetime = Query(..., description="ISO 8601 with offset; may be in the future"),
    ctx: RequestContext = Depends(get_request_context),
    service: LoadForecastService = Depends(get_load_forecast_service),
) -> LoadForecastResponse:
    """15-minute intervals, each from the newest forecast issued at or before its start: past
    intervals show what was predicted then (compare with the measured load)."""
    require_site_access(ctx, site_id)
    return LoadForecastResponse.of(await service.get_as_forecast(site_id, start, end))
