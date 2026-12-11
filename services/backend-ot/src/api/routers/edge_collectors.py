"""Edge collectors: pair a box with an edge-mode site, see what it last reported, replace its token."""

from typing import Any

from fastapi import APIRouter, status

from api.controllers.edge import (
    get_edge_collector,
    get_edge_collector_poll_plan,
    list_edge_collectors,
    pair_edge_collector,
    replace_edge_collector_token,
    unpair_edge_collector,
    update_edge_collector,
)
from api.error_handling import AppErrorRoute
from schemas.edge import (
    EdgeCollectorResponse,
    EdgeCollectorSettings,
    EdgeCollectorTokenResponse,
    EdgePollPlan,
)

router = APIRouter(prefix="/edge-collectors", route_class=AppErrorRoute)

_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such site, or the site has no edge collector"}}
_PAIR_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such site"},
    409: {"description": "The site is not in edge mode, or already has an edge collector"},
}


@router.get("", response_model=list[EdgeCollectorResponse], summary="List the paired edge collectors")
async def list_edge_collectors_endpoint() -> list[EdgeCollectorResponse]:
    return await list_edge_collectors()


@router.get(
    "/site/{site_id}", response_model=EdgeCollectorResponse, responses=_NOT_FOUND, summary="Get a site's edge collector"
)
async def get_edge_collector_endpoint(site_id: int) -> EdgeCollectorResponse:
    return await get_edge_collector(site_id)


@router.get(
    "/site/{site_id}/poll-plan",
    response_model=EdgePollPlan,
    responses=_NOT_FOUND,
    summary="The points a site's edge collector reads",
)
async def get_edge_collector_poll_plan_endpoint(site_id: int) -> EdgePollPlan:
    """The poll plan the box is meant to hold now: its devices and NATIVE points. While the box reports
    the current fingerprint, this is exactly what it reads."""
    return await get_edge_collector_poll_plan(site_id)


@router.post(
    "/site/{site_id}",
    response_model=EdgeCollectorTokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses=_PAIR_ERRORS,
    summary="Pair an edge collector with a site",
)
async def pair_edge_collector_endpoint(site_id: int, settings: EdgeCollectorSettings) -> EdgeCollectorTokenResponse:
    """The site must be in edge mode. The answer holds the box's token, shown only this once."""
    return await pair_edge_collector(site_id, settings)


@router.put(
    "/site/{site_id}",
    response_model=EdgeCollectorResponse,
    responses=_NOT_FOUND,
    summary="Change a site's edge collector settings",
)
async def update_edge_collector_endpoint(site_id: int, settings: EdgeCollectorSettings) -> EdgeCollectorResponse:
    """The box picks up a new aggregator address with its next plan check."""
    return await update_edge_collector(site_id, settings)


@router.post(
    "/site/{site_id}/token",
    response_model=EdgeCollectorTokenResponse,
    responses=_NOT_FOUND,
    summary="Replace a site's edge collector token",
)
async def replace_edge_collector_token_endpoint(site_id: int) -> EdgeCollectorTokenResponse:
    """The old token stops working at once; the new one is shown only this once."""
    return await replace_edge_collector_token(site_id)


@router.delete(
    "/site/{site_id}", response_model=EdgeCollectorResponse, responses=_NOT_FOUND, summary="Unpair a site's edge collector"
)
async def unpair_edge_collector_endpoint(site_id: int) -> EdgeCollectorResponse:
    """The box's token stops working. Returns the removed pairing."""
    return await unpair_edge_collector(site_id)
