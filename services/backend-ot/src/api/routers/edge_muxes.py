"""Edge muxes: pair a box with an edge-mode site, see what it last reported, replace its token."""

from typing import Any

from fastapi import APIRouter, Depends, status

from api.auth import CurrentPrincipal, authorize
from api.controllers.edge import (
    get_edge_mux,
    get_edge_mux_poll_plan,
    list_edge_muxes,
    pair_edge_mux,
    replace_edge_mux_token,
    unpair_edge_mux,
    update_edge_mux,
)
from api.error_handling import AppErrorRoute
from constants.auth import AUTH_PERMISSION_CONFIGURE_SITE
from schemas.edge import (
    EdgeMuxResponse,
    EdgeMuxSettings,
    EdgeMuxTokenResponse,
    EdgePollPlan,
)

router = APIRouter(
    prefix="/edge-muxes", route_class=AppErrorRoute,
    dependencies=[Depends(authorize(AUTH_PERMISSION_CONFIGURE_SITE))],
)

_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such site, or the site has no edge mux"}}
_PAIR_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such site"},
    409: {"description": "The site is not in edge mode, or already has an edge mux"},
}


@router.get("", response_model=list[EdgeMuxResponse], summary="List the paired edge muxes")
async def list_edge_muxes_endpoint(principal: CurrentPrincipal) -> list[EdgeMuxResponse]:
    """The boxes of the sites the caller can access."""
    muxes = await list_edge_muxes()
    return [mux for mux in muxes if principal.can_access_site(mux.site_id)]


@router.get(
    "/site/{site_id}", response_model=EdgeMuxResponse, responses=_NOT_FOUND, summary="Get a site's edge mux"
)
async def get_edge_mux_endpoint(site_id: int) -> EdgeMuxResponse:
    return await get_edge_mux(site_id)


@router.get(
    "/site/{site_id}/poll-plan",
    response_model=EdgePollPlan,
    responses=_NOT_FOUND,
    summary="The points a site's edge mux reads",
)
async def get_edge_mux_poll_plan_endpoint(site_id: int) -> EdgePollPlan:
    """The poll plan the box is meant to hold now: its devices and NATIVE points. While the box reports
    the current fingerprint, this is exactly what it reads."""
    return await get_edge_mux_poll_plan(site_id)


@router.post(
    "/site/{site_id}",
    response_model=EdgeMuxTokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses=_PAIR_ERRORS,
    summary="Pair an edge mux with a site",
)
async def pair_edge_mux_endpoint(site_id: int, settings: EdgeMuxSettings) -> EdgeMuxTokenResponse:
    """The site must be in edge mode. The answer holds the box's token, shown only this once."""
    return await pair_edge_mux(site_id, settings)


@router.put(
    "/site/{site_id}",
    response_model=EdgeMuxResponse,
    responses=_NOT_FOUND,
    summary="Change a site's edge mux settings",
)
async def update_edge_mux_endpoint(site_id: int, settings: EdgeMuxSettings) -> EdgeMuxResponse:
    """The box picks up a new aggregator address with its next plan check."""
    return await update_edge_mux(site_id, settings)


@router.post(
    "/site/{site_id}/token",
    response_model=EdgeMuxTokenResponse,
    responses=_NOT_FOUND,
    summary="Replace a site's edge mux token",
)
async def replace_edge_mux_token_endpoint(site_id: int) -> EdgeMuxTokenResponse:
    """The old token stops working at once; the new one is shown only this once."""
    return await replace_edge_mux_token(site_id)


@router.delete(
    "/site/{site_id}", response_model=EdgeMuxResponse, responses=_NOT_FOUND, summary="Unpair a site's edge mux"
)
async def unpair_edge_mux_endpoint(site_id: int) -> EdgeMuxResponse:
    """The box's token stops working. Returns the removed pairing."""
    return await unpair_edge_mux(site_id)
