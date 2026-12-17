"""Site profile endpoints: the registered profiles a site can be given (sites.profile)."""

from fastapi import APIRouter, Depends

from api.auth import CurrentPrincipal, authorize
from api.controllers.site_profiles import list_site_profiles
from api.error_handling import AppErrorRoute
from schemas.site_profiles import SiteProfileInfo

router = APIRouter(
    prefix="/site-profiles", tags=["site-profiles"], route_class=AppErrorRoute,
    dependencies=[Depends(authorize())],
)


@router.get(
    "",
    response_model=list[SiteProfileInfo],
    summary="List the registered site profiles and the site holding each",
)
async def get_site_profiles(principal: CurrentPrincipal) -> list[SiteProfileInfo]:
    """Profiles held by a site the caller can't access are left out."""
    profiles = await list_site_profiles()
    return [
        profile
        for profile in profiles
        if profile.site_id is None or principal.can_access_site(profile.site_id)
    ]
