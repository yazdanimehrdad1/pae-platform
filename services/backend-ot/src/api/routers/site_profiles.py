"""Site profile endpoints: the registered profiles a site can be given (sites.profile)."""

from fastapi import APIRouter

from api.controllers.site_profiles import list_site_profiles
from api.error_handling import AppErrorRoute
from schemas.site_profiles import SiteProfileInfo

router = APIRouter(prefix="/site-profiles", tags=["site-profiles"], route_class=AppErrorRoute)


@router.get(
    "",
    response_model=list[SiteProfileInfo],
    summary="List the registered site profiles and the site holding each",
)
async def get_site_profiles() -> list[SiteProfileInfo]:
    return await list_site_profiles()
