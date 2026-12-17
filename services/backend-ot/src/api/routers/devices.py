"""Device management endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.auth import authorize
from api.controllers.devices import (
    create_device,
    delete_device,
    get_all_devices,
    get_device_by_id,
    restore_device,
    update_device,
)
from api.controllers.pv_arrays import (
    delete_device_pv_array,
    get_device_pv_array,
    put_device_pv_array,
)
from api.error_handling import AppErrorRoute
from constants.auth import AUTH_PERMISSION_CONFIGURE_SITE
from schemas.api_models import (
    DeviceCreateRequest,
    DeviceDeleteResponse,
    DeviceUpdate,
    DeviceWithPoints,
    PvArrayConfigResponse,
    PvArrayConfigUpsertRequest,
)

router = APIRouter(
    prefix="/devices", tags=["devices"], route_class=AppErrorRoute,
    dependencies=[Depends(authorize(AUTH_PERMISSION_CONFIGURE_SITE))],
)


@router.get(
    "/site/{site_id}/devices",
    response_model=list[DeviceWithPoints],
    summary="List all devices at a site",
)
async def get_all_devices_endpoint(
    site_id: int,
    include_deleted: bool = Query(False, description="Include soft-deleted devices"),
) -> list[DeviceWithPoints]:
    return await get_all_devices(site_id, include_deleted=include_deleted)


@router.post(
    "/site/{site_id}/devices",
    response_model=DeviceWithPoints,
    status_code=status.HTTP_201_CREATED,
    summary="Create a device at a site",
)
async def create_new_device(site_id: int, device: DeviceCreateRequest) -> DeviceWithPoints:
    return await create_device(device, site_id=site_id)


@router.get(
    "/site/{site_id}/devices/{device_id}",
    response_model=DeviceWithPoints,
    summary="Get a device by ID",
)
async def get_device(
    site_id: int,
    device_id: int,
    include_deleted: bool = Query(False, description="Return the device even if soft-deleted"),
) -> DeviceWithPoints:
    return await get_device_by_id(site_id, device_id, include_deleted=include_deleted)


@router.put(
    "/site/{site_id}/devices/{device_id}",
    response_model=DeviceWithPoints,
    summary="Update a device",
)
async def update_existing_device(
    site_id: int, device_id: int, device_update: DeviceUpdate
) -> DeviceWithPoints:
    return await update_device(device_id, device_update, site_id=site_id)


@router.delete(
    "/site/{site_id}/devices/{device_id}",
    response_model=DeviceDeleteResponse,
    summary="Soft- or hard-delete a device",
)
async def delete_existing_device(
    site_id: int,
    device_id: int,
    mode: Literal["soft", "hard"] = Query(
        "soft",
        description="soft: preserves device_id — restorable via /restore. hard: permanent deletion, requires confirm=true.",
    ),
    confirm: bool = Query(False, description="Must be true to execute a hard delete"),
) -> DeviceDeleteResponse:
    deleted_device = await delete_device(device_id, site_id=site_id, mode=mode, confirm=confirm)

    if deleted_device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Device with id {device_id} not found in site '{site_id}'")
    return DeviceDeleteResponse(device_id=deleted_device.device_id, site_id=deleted_device.site_id, mode=mode)


@router.post(
    "/site/{site_id}/devices/{device_id}/restore",
    response_model=DeviceWithPoints,
    summary="Restore a soft-deleted device",
)
async def restore_existing_device(site_id: int, device_id: int) -> DeviceWithPoints:
    """Restore a soft-deleted device and all its soft-deleted points under the same device_id."""
    return await restore_device(device_id, site_id=site_id)


@router.get(
    "/site/{site_id}/devices/{device_id}/pv-array",
    response_model=PvArrayConfigResponse,
    summary="Get a PV or inverter device's PV array config",
)
async def get_device_pv_array_endpoint(site_id: int, device_id: int) -> PvArrayConfigResponse:
    """404 if the device isn't in the site or has no config; 400 if it isn't a PV or INVERTER device."""
    return await get_device_pv_array(site_id, device_id)


@router.put(
    "/site/{site_id}/devices/{device_id}/pv-array",
    response_model=PvArrayConfigResponse,
    summary="Create or replace a PV or inverter device's PV array config",
)
async def put_device_pv_array_endpoint(
    site_id: int, device_id: int, config: PvArrayConfigUpsertRequest
) -> PvArrayConfigResponse:
    """Replaces every field (omitted optional fields take their defaults). 404 if the device isn't
    in the site; 400 if it isn't a PV or INVERTER device."""
    return await put_device_pv_array(site_id, device_id, config)


@router.delete(
    "/site/{site_id}/devices/{device_id}/pv-array",
    response_model=PvArrayConfigResponse,
    summary="Delete a PV or inverter device's PV array config",
)
async def delete_device_pv_array_endpoint(site_id: int, device_id: int) -> PvArrayConfigResponse:
    """Returns the deleted config. 404 if the device isn't in the site or has no config."""
    return await delete_device_pv_array(site_id, device_id)
