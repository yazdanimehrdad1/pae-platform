"""Site management endpoints."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BeforeValidator

from api.auth import CurrentPrincipal, authorize, require_permission
from api.controllers.pv_arrays import get_site_pv_arrays
from api.controllers.site_health import get_site_health
from api.controllers.sites import (
    create_site,
    delete_site,
    delete_site_sld,
    get_all_sites,
    get_comprehensive_site,
    get_site_by_id,
    get_site_sld,
    put_site_sld,
    restore_site,
    update_site,
)
from api.controllers.sld_values import get_sld_values
from api.error_handling import AppErrorRoute
from constants.auth import AUTH_PERMISSION_CONFIGURE_SITE, AUTH_PERMISSION_MANAGE_SITES
from schemas.api_models import (
    PvArrayConfigResponse,
    Severity,
    SiteComprehensiveResponse,
    SiteCreateRequest,
    SiteDeleteResponse,
    SiteHealthResponse,
    SiteResponse,
    SiteSldResponse,
    SiteSldUpsertRequest,
    SiteUpdateRequest,
    SldNotFoundResponse,
    SldValuesResponse,
)

router = APIRouter(
    prefix="/sites", tags=["sites"], route_class=AppErrorRoute,
    dependencies=[Depends(authorize(AUTH_PERMISSION_CONFIGURE_SITE))],
)
# Creating, deleting and restoring a site need manage_sites (super_admin) on top.
_MANAGE_SITES = Depends(require_permission(AUTH_PERMISSION_MANAGE_SITES))


@router.get("", response_model=list[SiteResponse], summary="List all sites")
async def get_all_sites_endpoint(
    principal: CurrentPrincipal,
    include_deleted: bool = Query(False, description="Include soft-deleted sites"),
) -> list[SiteResponse]:
    """The sites the caller can access."""
    sites = await get_all_sites(include_deleted=include_deleted)
    return [site for site in sites if principal.can_access_site(site.site_id)]


@router.post(
    "",
    response_model=SiteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a site",
    dependencies=[_MANAGE_SITES],
)
async def create_new_site(site: SiteCreateRequest) -> SiteResponse:
    return await create_site(site)


@router.get("/{site_id}", response_model=SiteResponse, summary="Get a site by ID")
async def get_site(
    site_id: int,
    include_deleted: bool = Query(False, description="Return the site even if soft-deleted"),
) -> SiteResponse:
    site = await get_site_by_id(site_id, include_deleted=include_deleted)

    if site is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Site with id {site_id} not found")
    return site


@router.put("/{site_id}", response_model=SiteResponse, summary="Update a site")
async def update_site_endpoint(site_id: int, site_update: SiteUpdateRequest) -> SiteResponse:
    return await update_site(site_id, site_update)


@router.delete(
    "/{site_id}",
    response_model=SiteDeleteResponse,
    summary="Soft- or hard-delete a site",
    dependencies=[_MANAGE_SITES],
)
async def delete_site_endpoint(
    site_id: int,
    mode: Literal["soft", "hard"] = Query(
        "soft",
        description="soft: preserves site_id — restorable via /restore. hard: permanent deletion, requires confirm=true and no active devices.",
    ),
    confirm: bool = Query(False, description="Must be true to execute a hard delete"),
) -> SiteDeleteResponse:
    deleted_site = await delete_site(site_id, mode=mode, confirm=confirm)

    if deleted_site is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Site with id {site_id} not found")
    return SiteDeleteResponse(site_id=deleted_site.site_id, mode=mode)


@router.post(
    "/{site_id}/restore",
    response_model=SiteResponse,
    summary="Restore a soft-deleted site",
    dependencies=[_MANAGE_SITES],
)
async def restore_site_endpoint(site_id: int) -> SiteResponse:
    """Restore a soft-deleted site, all its soft-deleted devices, and their soft-deleted points."""
    site = await restore_site(site_id)

    if site is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Site with id {site_id} not found")
    return site


@router.get(
    "/comprehensive/{site_id}",
    response_model=SiteComprehensiveResponse,
    summary="Get a site with its devices and their categorized points",
)
async def get_comprehensive_site_endpoint(site_id: int) -> SiteComprehensiveResponse:
    site = await get_comprehensive_site(site_id)

    if site is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Site with id {site_id} not found")
    return site


@router.get(
    "/{site_id}/sld",
    responses={404: {"model": SldNotFoundResponse, "description": "No such site, or the site has no diagram yet"}},
    response_model=SiteSldResponse,
    summary="Get a site's single line diagram",
)
async def get_site_sld_endpoint(site_id: int) -> SiteSldResponse:
    return await get_site_sld(site_id)


@router.put(
    "/{site_id}/sld",
    responses={404: {"model": SldNotFoundResponse, "description": "No such site, or the site has no diagram yet"}},
    response_model=SiteSldResponse,
    summary="Create or replace a site's single line diagram",
)
async def put_site_sld_endpoint(site_id: int, request: SiteSldUpsertRequest) -> SiteSldResponse:
    """Omit `revision` to create the site's first diagram; send the revision you read to replace it (409 if it is no longer current)."""
    return await put_site_sld(site_id, request)


@router.delete(
    "/{site_id}/sld",
    responses={404: {"model": SldNotFoundResponse, "description": "No such site, or the site has no diagram yet"}},
    response_model=SiteSldResponse,
    summary="Delete a site's single line diagram",
)
async def delete_site_sld_endpoint(site_id: int) -> SiteSldResponse:
    """Returns the deleted diagram."""
    return await delete_site_sld(site_id)


@router.get(
    "/{site_id}/sld/values",
    responses={404: {"model": SldNotFoundResponse, "description": "No such site, or the site has no diagram yet"}},
    response_model=SldValuesResponse,
    summary="Get the live values of a site's SLD elements that are linked to devices",
)
async def get_site_sld_values_endpoint(site_id: int) -> SldValuesResponse:
    """Per linked element: the latest value of each role (null = not available) and, for bess/pv,
    the device health the site profile declares. Poll it to keep the info boxes live."""
    return await get_sld_values(site_id)


def _uppercase(value: object) -> object:
    """Accept any casing for a severity in the query string."""
    return value.upper() if isinstance(value, str) else value


@router.get(
    "/{site_id}/health",
    response_model=SiteHealthResponse,
    summary="Get the ALARM-class points that are set, per device",
)
async def get_site_health_endpoint(
    site_id: int,
    severity: list[Annotated[Severity, BeforeValidator(_uppercase)]] | None = Query(
        None, description="Only evaluate ALARM points of these severities (repeatable); omit for all"
    ),
    device_ids: list[int] | None = Query(
        None, description="Only evaluate these devices of the site (repeatable); omit for all"
    ),
) -> SiteHealthResponse:
    """Per device: the ALARM points whose latest reading is non-zero (bitfield points list the
    bits that are set), counts per severity, and the points that have never reported (unknown).
    A device id that isn't a device of the site is 404."""
    return await get_site_health(site_id, severities=severity, device_ids=device_ids)


@router.get(
    "/{site_id}/pv-arrays",
    response_model=list[PvArrayConfigResponse],
    summary="Get the PV array configs of a site's devices",
)
async def get_site_pv_arrays_endpoint(site_id: int) -> list[PvArrayConfigResponse]:
    """One entry per active PV or INVERTER device that has a PV array config (orientation,
    DC/AC ratings, losses, temperature coefficient). Empty if none is configured; 404 if the
    site doesn't exist."""
    return await get_site_pv_arrays(site_id)
