"""Expand a library tariff onto the 15-minute slot grid for the LP and the rules: an import and
export price per slot, and the slots each demand charge covers in each billing month.

The library tariff (URDB's shape) has tiers; the dispatch sees each period's **first tier**
(plus the month's fuel adjustment), which is the marginal price for most of a month. Fixed and
minimum charges don't depend on dispatch and are left out. A run is billed in full afterwards
with `tariffs/bill.py`, tiers included, so what a user sees is the real bill.

Demand charges become one period per billing month: each time-of-use demand period
(`demand:<period>`) over its hours, and the flat demand (`flat_demand`) over every hour. A charge
whose first tier is free is left out.
"""

from datetime import datetime

from optimizer.constants.scheduling import SCHEDULING_SLOT
from optimizer.constants.tariffs import TARIFF_FIRST_WEEKEND_DAY
from optimizer.schemas.scheduling import DemandPeriod, DemandPeriodKey, SiteTariff, SlotTariff
from optimizer.schemas.tariffs import RateTier, TouSchedule
from optimizer.utils.exceptions import SchedulingInputError

FLAT_DEMAND_CHARGE = "flat_demand"


def tou_demand_charge(period: int) -> str:
    return f"demand:{period}"


def billing_month(local: datetime) -> str:
    return f"{local.year:04d}-{local.month:02d}"


def period_at(schedule: TouSchedule, local: datetime) -> int:
    """The TOU period of a slot starting at this local time."""
    matrix = schedule.weekend if local.weekday() >= TARIFF_FIRST_WEEKEND_DAY else schedule.weekday
    return matrix[local.month - 1][local.hour]


def _first_tier(tiers: list[RateTier]) -> RateTier:
    return tiers[0]


def expand_tariff(tariff: SiteTariff, start: datetime, slot_count: int) -> SlotTariff:
    """The tariff over `slot_count` slots from `start` (aware). A horizon over a month boundary
    gets one demand period per charge per month."""
    if start.tzinfo is None:
        raise SchedulingInputError("start needs a UTC offset")
    body, zone = tariff.body, tariff.zone
    energy, demand, flat = body.energy, body.demand, body.flat_demand

    import_prices: list[float] = []
    export_prices: list[float] = []
    period_slots: dict[DemandPeriodKey, list[int]] = {}
    period_rates: dict[DemandPeriodKey, float] = {}
    for index in range(slot_count):
        local = (start + SCHEDULING_SLOT * index).astimezone(zone)
        month = billing_month(local)
        if energy is None:
            import_prices.append(0.0)
            export_prices.append(body.export_price_per_kwh)
        else:
            tier = _first_tier(energy.periods[period_at(energy.schedule, local)])
            fuel = (
                energy.fuel_adjustments_monthly[local.month - 1]
                if energy.fuel_adjustments_monthly
                else 0.0
            )
            import_prices.append(tier.price + fuel)
            export_prices.append(tier.sell if tier.sell is not None else body.export_price_per_kwh)

        charges: list[tuple[str, float]] = []
        if demand is not None:
            period = period_at(demand.schedule, local)
            charges.append((tou_demand_charge(period), _first_tier(demand.periods[period]).price))
        if flat is not None:
            tiers = flat.periods[flat.months[local.month - 1]]
            charges.append((FLAT_DEMAND_CHARGE, _first_tier(tiers).price))
        for name, rate in charges:
            if rate > 0:
                key = (name, month)
                period_slots.setdefault(key, []).append(index)
                period_rates[key] = rate

    return SlotTariff(
        import_price_per_kwh=tuple(import_prices),
        export_price_per_kwh=tuple(export_prices),
        demand_periods=tuple(
            DemandPeriod(
                charge_name=name,
                billing_month=month,
                rate_per_kw_month=period_rates[(name, month)],
                slot_indices=tuple(indices),
            )
            for (name, month), indices in period_slots.items()
        ),
    )
