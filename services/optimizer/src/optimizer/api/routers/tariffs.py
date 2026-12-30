"""The tariff library: list, import a URDB rate (as intelli-gateway served it to the page), enter
one by hand, edit or refresh (each change a new version), read a version, delete."""

from fastapi import APIRouter, Depends, Response

from optimizer.api.dependencies import get_tariff_service
from optimizer.schemas.api_models import TariffWriteRequest, UrdbImportRequest
from optimizer.schemas.tariffs import Tariff, TariffSummary, TariffVersion
from optimizer.tariffs.service import TariffService

router = APIRouter(prefix="/tariffs", tags=["tariffs"])


@router.get("", response_model=list[TariffSummary], summary="List the tariff library")
async def list_tariffs(service: TariffService = Depends(get_tariff_service)) -> list[TariffSummary]:
    return await service.list_tariffs()


@router.post("", response_model=Tariff, status_code=201, summary="Enter a tariff by hand")
async def create_tariff(
    body: TariffWriteRequest, service: TariffService = Depends(get_tariff_service)
) -> Tariff:
    return await service.create_manual(body.name, body.body)


@router.post(
    "/urdb",
    response_model=Tariff,
    status_code=201,
    summary="Import a URDB rate (the body intelli-gateway returned) as a new tariff",
)
async def import_tariff(
    body: UrdbImportRequest, service: TariffService = Depends(get_tariff_service)
) -> Tariff:
    return await service.import_urdb(body.name, body.rate)


@router.get("/{tariff_id}", response_model=Tariff, summary="A tariff: current body, versions")
async def get_tariff(
    tariff_id: int, service: TariffService = Depends(get_tariff_service)
) -> Tariff:
    return await service.get(tariff_id)


@router.put(
    "/{tariff_id}",
    response_model=Tariff,
    summary="Edit a tariff: a new version when the body changed (a rename otherwise)",
)
async def edit_tariff(
    tariff_id: int, body: TariffWriteRequest, service: TariffService = Depends(get_tariff_service)
) -> Tariff:
    return await service.edit(tariff_id, body.name, body.body)


@router.post(
    "/{tariff_id}/urdb",
    response_model=Tariff,
    summary="Refresh from URDB: a new version when the rate (or the rate replacing it) changed",
)
async def refresh_tariff(
    tariff_id: int, body: UrdbImportRequest, service: TariffService = Depends(get_tariff_service)
) -> Tariff:
    """`name` is ignored here (rename with PUT)."""
    return await service.refresh_urdb(tariff_id, body.rate)


@router.get(
    "/{tariff_id}/versions/{version}",
    response_model=TariffVersion,
    summary="One version of a tariff",
)
async def get_tariff_version(
    tariff_id: int, version: int, service: TariffService = Depends(get_tariff_service)
) -> TariffVersion:
    return await service.get_version(tariff_id, version)


@router.delete(
    "/{tariff_id}",
    status_code=204,
    summary="Delete a tariff and its versions (409 while a study uses it)",
)
async def delete_tariff(
    tariff_id: int, service: TariffService = Depends(get_tariff_service)
) -> Response:
    await service.delete(tariff_id)
    return Response(status_code=204)
