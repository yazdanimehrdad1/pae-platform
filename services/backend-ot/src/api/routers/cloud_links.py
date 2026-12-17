"""Cloud links: per-site aggregator address for the cloud poller (cloud-mode sites)."""

from typing import Any

from fastapi import APIRouter, Depends

from api.auth import authorize
from api.controllers.cloud_links import delete_cloud_link, get_cloud_link, put_cloud_link
from constants.auth import AUTH_PERMISSION_CONFIGURE_SITE
from schemas.api_models import CloudLinkResponse, CloudLinkUpsertRequest

router = APIRouter(
    prefix="/cloud-links",
    dependencies=[Depends(authorize(AUTH_PERMISSION_CONFIGURE_SITE))],
)

_SITE_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such site"}}
_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such site, or the site has no cloud link (it uses the default aggregator)"}}


@router.get(
    "/site/{site_id}",
    response_model=CloudLinkResponse,
    responses=_NOT_FOUND,
    summary="Get a site's cloud link",
)
async def get_cloud_link_endpoint(site_id: int) -> CloudLinkResponse:
    return await get_cloud_link(site_id)


@router.put(
    "/site/{site_id}",
    response_model=CloudLinkResponse,
    responses=_SITE_NOT_FOUND,
    summary="Create or replace a site's cloud link",
)
async def put_cloud_link_endpoint(site_id: int, request: CloudLinkUpsertRequest) -> CloudLinkResponse:
    """The cloud poller reads this site's aggregator at this address from its next poll.
    An 'allow_list' link needs allow_list_risk_accepted=true (422 otherwise)."""
    return await put_cloud_link(site_id, request)


@router.delete(
    "/site/{site_id}",
    response_model=CloudLinkResponse,
    responses=_NOT_FOUND,
    summary="Delete a site's cloud link",
)
async def delete_cloud_link_endpoint(site_id: int) -> CloudLinkResponse:
    """The site goes back to the default aggregator. Returns the deleted link."""
    return await delete_cloud_link(site_id)
