"""A URDB rate as intelli-gateway serves it -> a tariff body. Pure. Raises TariffInputError (422)
when the rate can't be billed (e.g. a malformed schedule the gateway let through)."""

from pydantic import ValidationError

from optimizer.schemas.intelli_gateway import GatewayRateTier, GatewayUtilityRate
from optimizer.schemas.tariffs import RateTier, TariffBody, UrdbOrigin
from optimizer.utils.exceptions import TariffInputError


def _tiers(periods: list[list[GatewayRateTier]]) -> list[list[RateTier]]:
    return [
        [
            RateTier(
                rate=tier.rate,
                adjustment=tier.adjustment,
                max_units=tier.max_units if tier.max_units and tier.max_units > 0 else None,
                unit=tier.unit,
                sell=tier.sell,
            )
            for tier in period
        ]
        for period in periods
    ]


def body_from_gateway(rate: GatewayUtilityRate) -> TariffBody:
    energy = rate.energy
    demand = rate.demand
    flat = rate.flat_demand
    try:
        return TariffBody.model_validate(
            {
                "utility": rate.utility,
                "rate_name": rate.name,
                "sector": rate.sector,
                "energy": None
                if energy is None
                else {
                    "periods": _tiers(energy.periods),
                    "schedule": energy.schedule.model_dump(),
                    "fuel_adjustments_monthly": energy.fuel_adjustments_monthly,
                },
                "demand": None
                if demand is None
                else {
                    "periods": _tiers(demand.periods),
                    "schedule": demand.schedule.model_dump(),
                    "unit": demand.unit,
                    "window_minutes": demand.window_minutes,
                },
                "flat_demand": None
                if flat is None
                else {"periods": _tiers(flat.periods), "months": flat.months, "unit": flat.unit},
                "fixed_charge": None
                if rate.fixed_charge is None
                else rate.fixed_charge.model_dump(),
                "minimum_charge": None
                if rate.minimum_charge is None
                else rate.minimum_charge.model_dump(),
                "net_metering": rate.net_metering,
                "comments": rate.comments,
                "unsupported": rate.unsupported,
                "urdb": UrdbOrigin(
                    label=rate.label,
                    uri=rate.uri,
                    source_url=rate.source_url,
                    start_date=rate.start_date,
                    end_date=rate.end_date,
                    supersedes=rate.supersedes,
                    revised_at=rate.revised_at,
                    fetched_at=rate.fetched_at,
                ),
            }
        )
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in detail['loc'])}: {detail['msg']}"
            for detail in error.errors()[:3]
        )
        raise TariffInputError(f"the rate can't be billed: {problems}") from error
