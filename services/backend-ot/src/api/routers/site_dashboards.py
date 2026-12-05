"""Site dashboard endpoints: a site's dashboards (time range + panels), built and arranged in the UI.

Every change to dashboards (create, update, delete, reorder, ranking) goes through this router, so a
permission check added later belongs here, in one place."""

from typing import NoReturn

from fastapi import APIRouter, HTTPException, status

from dashboards import service
from dashboards.panel_types import panel_type_specs
from logger import get_logger
from schemas.dashboards.api import (
    PanelTypeSpec,
    SiteDashboardCreateRequest,
    SiteDashboardOrderRequest,
    SiteDashboardRankingRequest,
    SiteDashboardResponse,
    SiteDashboardUpdateRequest,
)
from utils.exceptions import AppError

router = APIRouter(prefix="/site-dashboards", tags=["site-dashboards"])
logger = get_logger(__name__)


def _dashboard_error(e: Exception) -> NoReturn:
    """Map an exception to an HTTPException. Never returns."""
    if isinstance(e, AppError):
        detail = {"error": type(e).__name__, "message": e.message}
        if e.payload:
            detail.update(e.payload)
        raise HTTPException(status_code=e.http_status_code, detail=detail) from e
    logger.error(f"Unexpected error: {e}", exc_info=True)
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An internal server error occurred"
    ) from e


@router.get(
    "/panel-types",
    response_model=list[PanelTypeSpec],
    summary="The panel types a dashboard may hold, with their limits",
)
async def list_panel_types() -> list[PanelTypeSpec]:
    """Each panel type in the order to offer them: what its targets may be (any series, points,
    measured points or status points) and how many, the most items of its other lists, and the
    bounds and defaults of its numeric options. Read from the panel models a save is checked
    against, so the UI offers only what is accepted."""
    return panel_type_specs()


@router.get(
    "/site/{site_id}",
    response_model=list[SiteDashboardResponse],
    summary="List a site's dashboards, in order",
)
async def list_dashboards(site_id: int) -> list[SiteDashboardResponse]:
    """Each with its `problems`: what no longer fits the site (e.g. a deleted point)."""
    try:
        return await service.list_dashboards(site_id)
    except Exception as e:
        _dashboard_error(e)


@router.post(
    "/site/{site_id}",
    response_model=SiteDashboardResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a dashboard",
)
async def create_dashboard(site_id: int, body: SiteDashboardCreateRequest) -> SiteDashboardResponse:
    """Added after the site's other dashboards. Every point, device and site function the
    definition names must be on this site and fit its panel (400, with `errors`); the name is
    unique per site ignoring case (409)."""
    try:
        return await service.create_dashboard(site_id, body)
    except Exception as e:
        _dashboard_error(e)


@router.put(
    "/site/{site_id}/order",
    response_model=list[SiteDashboardResponse],
    summary="Set the order of a site's dashboards",
)
async def reorder_dashboards(site_id: int, body: SiteDashboardOrderRequest) -> list[SiteDashboardResponse]:
    """`dashboard_ids` must list every dashboard of the site once (400 otherwise)."""
    try:
        return await service.reorder_dashboards(site_id, body)
    except Exception as e:
        _dashboard_error(e)


@router.put(
    "/site/{site_id}/ranking",
    response_model=list[SiteDashboardResponse],
    summary="Rank a site's dashboards for the Sites page",
)
async def rank_dashboards(site_id: int, body: SiteDashboardRankingRequest) -> list[SiteDashboardResponse]:
    """The Sites page shows a site's ranked dashboards (at most 5), rank 1 first. `dashboard_ids`
    get ranks 1, 2, ... in order; the site's other dashboards lose theirs. A site's first dashboard
    gets rank 1 when it is created. Returns the site's dashboards in tab order; versions are
    unchanged (404 for a dashboard not on the site, 400 for one named twice)."""
    try:
        return await service.rank_dashboards(site_id, body)
    except Exception as e:
        _dashboard_error(e)


@router.get(
    "/site/{site_id}/{dashboard_id}",
    response_model=SiteDashboardResponse,
    summary="Get a dashboard",
)
async def get_dashboard(site_id: int, dashboard_id: int) -> SiteDashboardResponse:
    try:
        return await service.get_dashboard(site_id, dashboard_id)
    except Exception as e:
        _dashboard_error(e)


@router.put(
    "/site/{site_id}/{dashboard_id}",
    response_model=SiteDashboardResponse,
    summary="Update a dashboard",
)
async def update_dashboard(site_id: int, dashboard_id: int, body: SiteDashboardUpdateRequest) -> SiteDashboardResponse:
    """Omitted fields keep their value; a definition is checked like on create. `version` must be
    the dashboard's current version (409 with `current_version` when someone saved in between);
    every save bumps it."""
    try:
        return await service.update_dashboard(site_id, dashboard_id, body)
    except Exception as e:
        _dashboard_error(e)


@router.delete(
    "/site/{site_id}/{dashboard_id}",
    response_model=SiteDashboardResponse,
    summary="Delete a dashboard",
)
async def delete_dashboard(site_id: int, dashboard_id: int) -> SiteDashboardResponse:
    """Returns the dashboard as it was."""
    try:
        return await service.delete_dashboard(site_id, dashboard_id)
    except Exception as e:
        _dashboard_error(e)
