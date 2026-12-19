"""Utility rate (electricity tariff) endpoints for the BESS sizing page. Thin: check the login,
call UtilityRateService, return its models. Any logged-in user may read them (public tariffs,
not site data). Nothing is stored here: the page hands the chosen rate to the optimizer."""

from typing import Any

from fastapi import APIRouter, Depends, Path, Query

from intelli_gateway.api.dependencies import get_request_context, get_utility_rate_service
from intelli_gateway.constants.utility_rates import (
    UTILITY_RATES_DEFAULT_RADIUS_MILES,
    UTILITY_RATES_MAX_RADIUS_MILES,
)
from intelli_gateway.schemas.api_models.responses import ErrorResponse
from intelli_gateway.schemas.context import RequestContext
from intelli_gateway.schemas.utility_rates import (
    UtilityRate,
    UtilityRateSearch,
    UtilityRateStatus,
    UtilitySector,
)
from intelli_gateway.utility_rates.service import UtilityRateService

router = APIRouter(prefix="/v1/utility-rates", tags=["utility-rates"])

# URDB labels are 24 hex characters; allow some slack, refuse anything that isn't an id.
LABEL = Path(pattern=r"^[A-Za-z0-9]{8,64}$", description="The rate's id in the rate database")
UNAVAILABLE: dict[int | str, dict[str, Any]] = {
    503: {"model": ErrorResponse, "description": "Not set up, or URDB is down"}
}


@router.get(
    "",
    response_model=UtilityRateSearch,
    summary="Rates in effect now near a location or of one utility",
    responses={422: {"model": ErrorResponse}, **UNAVAILABLE},
)
async def search_utility_rates(
    location: str | None = Query(
        None, max_length=200, description="A US ZIP code or street address"
    ),
    utility: str | None = Query(
        None, max_length=200, description="A utility's name as the rate database spells it"
    ),
    sector: UtilitySector = Query("Commercial"),
    radius_miles: int = Query(
        UTILITY_RATES_DEFAULT_RADIUS_MILES,
        ge=0,
        le=UTILITY_RATES_MAX_RADIUS_MILES,
        description="Utilities within this distance of the location",
    ),
    _ctx: RequestContext = Depends(get_request_context),
    service: UtilityRateService = Depends(get_utility_rate_service),
) -> UtilityRateSearch:
    """Exactly one of `location` and `utility`. Only summaries: fetch one rate for its charges."""
    return await service.search(
        location=location, utility=utility, sector=sector, radius_miles=radius_miles
    )


@router.get(
    "/{label}",
    response_model=UtilityRate,
    summary="One rate with every charge, normalized",
    responses={404: {"model": ErrorResponse}, **UNAVAILABLE},
)
async def get_utility_rate(
    label: str = LABEL,
    _ctx: RequestContext = Depends(get_request_context),
    service: UtilityRateService = Depends(get_utility_rate_service),
) -> UtilityRate:
    return await service.get(label)


@router.get(
    "/{label}/status",
    response_model=UtilityRateStatus,
    summary="Is this rate still current: ended, superseded, or edited since a copy was taken",
    responses=UNAVAILABLE,
)
async def get_utility_rate_status(
    label: str = LABEL,
    _ctx: RequestContext = Depends(get_request_context),
    service: UtilityRateService = Depends(get_utility_rate_service),
) -> UtilityRateStatus:
    """A rate the database no longer has answers `found: false` (not 404), so a saved copy can
    show it as withdrawn."""
    return await service.status(label)
