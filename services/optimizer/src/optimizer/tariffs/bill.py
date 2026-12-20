"""The monthly bill of a 15-minute grid profile under a tariff. Pure.

`BillingCalendar` is built once per profile and tariff (which period each slot falls in);
`monthly_bills` then prices any grid profile on that slot grid (the original load, or the load
with a battery), so sizing prices every candidate without recomputing calendars.

What is billed, per calendar month in the billing time zone:
- **energy**: each slot's import at its period's price; tiers by the month's import so far (in
  kWh, URDB's usual unit); plus the month's fuel adjustment. Export earns the tier's `sell`
  price, else the tariff's `export_price_per_kwh`
- **time-of-use demand**: per period, the month's highest 15-minute import in that period's
  hours, priced through the period's tiers (kW)
- **flat demand**: the month's highest 15-minute import, priced by the period its month uses
- **fixed charge** (a full month's worth) and the **minimum charge** (the month's bill is at
  least it)

Simplifications, reported in `notes`: holidays bill as weekdays; tiers in other units (daily,
per kW) bill at the first tier; demand in kVA or hp is billed as kW; a demand window other than
15 minutes is billed on 15-minute means; net-metering rules are not modelled (export is paid
per kWh at once).
"""

from dataclasses import dataclass, field
from datetime import datetime, tzinfo

from optimizer.constants.sizing import SIZING_SLOT, SIZING_SLOT_HOURS
from optimizer.constants.tariffs import (
    TARIFF_DAYS_PER_YEAR,
    TARIFF_FIRST_WEEKEND_DAY,
    TARIFF_KW_DEMAND_UNITS,
    TARIFF_MONTHLY_ENERGY_TIER_UNITS,
    TARIFF_MONTHS_PER_YEAR,
)
from optimizer.schemas.tariffs import FixedCharge, RateTier, TariffBody, TouSchedule

STANDARD_DEMAND_WINDOW_MINUTES = 15


@dataclass(frozen=True)
class BillingMonth:
    label: str  # YYYY-MM in the billing zone
    first: int  # first slot index
    end: int  # one past the last slot index
    month_of_year: int  # 0 = January
    days_in_month: float


@dataclass(frozen=True)
class BillingCalendar:
    months: list[BillingMonth]
    energy_period: list[int] | None  # per slot; None without energy charges
    demand_period: list[int] | None  # per slot; None without time-of-use demand charges
    notes: list[str]


@dataclass
class MonthBill:
    label: str
    energy_cost: float = 0.0  # import cost minus export credit
    demand_cost: float = 0.0  # time-of-use demand
    flat_demand_cost: float = 0.0
    fixed_cost: float = 0.0
    minimum_top_up: float = 0.0  # added to reach the minimum charge
    peak_kw: float = 0.0
    period_peaks_kw: dict[int, float] = field(default_factory=dict[int, float])

    @property
    def total(self) -> float:
        return (
            self.energy_cost
            + self.demand_cost
            + self.flat_demand_cost
            + self.fixed_cost
            + self.minimum_top_up
        )


def _days_in_month(year: int, month: int) -> float:
    next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
    return float((datetime(next_year, next_month, 1) - datetime(year, month, 1)).days)


def _period_of(schedule: TouSchedule, local: datetime) -> int:
    matrix = schedule.weekend if local.weekday() >= TARIFF_FIRST_WEEKEND_DAY else schedule.weekday
    return matrix[local.month - 1][local.hour]


def billing_calendar(
    start: datetime, slot_count: int, zone: tzinfo, tariff: TariffBody | None
) -> BillingCalendar:
    """Months and per-slot periods (no periods without a tariff). A slot belongs to the hour
    (local time) it starts in."""
    months: list[BillingMonth] = []
    energy_period: list[int] | None = [] if tariff is not None and tariff.energy else None
    demand_period: list[int] | None = [] if tariff is not None and tariff.demand else None
    current = ""
    first = 0
    month_of_year = 0
    days = 0.0
    for index in range(slot_count):
        local = (start + SIZING_SLOT * index).astimezone(zone)
        label = f"{local.year:04d}-{local.month:02d}"
        if label != current:
            if current:
                months.append(BillingMonth(current, first, index, month_of_year, days))
            current, first = label, index
            month_of_year, days = local.month - 1, _days_in_month(local.year, local.month)
        if energy_period is not None and tariff is not None and tariff.energy is not None:
            energy_period.append(_period_of(tariff.energy.schedule, local))
        if demand_period is not None and tariff is not None and tariff.demand is not None:
            demand_period.append(_period_of(tariff.demand.schedule, local))
    if current:
        months.append(BillingMonth(current, first, slot_count, month_of_year, days))
    notes = _notes(tariff) if tariff is not None else []
    return BillingCalendar(months, energy_period, demand_period, notes)


def _notes(tariff: TariffBody) -> list[str]:
    notes = ["Public holidays are billed as the weekday they fall on."]
    energy_units = {
        tier.unit for tiers in (tariff.energy.periods if tariff.energy else []) for tier in tiers
    }
    tiered = tariff.energy is not None and any(len(tiers) > 1 for tiers in tariff.energy.periods)
    if tiered and not energy_units <= TARIFF_MONTHLY_ENERGY_TIER_UNITS:
        notes.append("Energy tiers in daily or per-kW units are billed at their first tier.")
    for name, unit in (
        ("Time-of-use demand", tariff.demand.unit if tariff.demand else None),
        ("Flat demand", tariff.flat_demand.unit if tariff.flat_demand else None),
    ):
        if unit not in TARIFF_KW_DEMAND_UNITS:
            notes.append(f"{name} is in {unit}; it is billed as kW.")
    window = tariff.demand.window_minutes if tariff.demand else None
    if window is not None and window != STANDARD_DEMAND_WINDOW_MINUTES:
        notes.append(
            f"The demand window is {window:g} minutes; demand is billed on 15-minute means."
        )
    if tariff.net_metering:
        notes.append(
            f"{tariff.net_metering} rules are not modelled: export is credited per kWh at once."
        )
    if tariff.unsupported:
        notes.append("Charges left out of the bill: " + ", ".join(tariff.unsupported) + ".")
    return notes


def tiered_cost(quantity: float, tiers: list[RateTier]) -> float:
    """The cost of `quantity` units through tiers with cumulative `max_units` limits."""
    cost = 0.0
    floor = 0.0
    for tier in tiers:
        ceiling = tier.max_units if tier.max_units is not None else float("inf")
        if quantity <= floor:
            break
        cost += (min(quantity, ceiling) - floor) * tier.price
        floor = ceiling
    if quantity > floor and tiers:  # past the last tier's limit: the last tier's price
        cost += (quantity - floor) * tiers[-1].price
    return cost


def _tier_at(tiers: list[RateTier], used: float, monthly_units: bool) -> RateTier:
    if not monthly_units:
        return tiers[0]
    for tier in tiers:
        if tier.max_units is None or used < tier.max_units:
            return tier
    return tiers[-1]


def _fixed_for_month(charge: FixedCharge | None, days_in_month: float) -> float:
    if charge is None:
        return 0.0
    if charge.per == "day":
        return charge.amount * days_in_month
    if charge.per == "month":
        return charge.amount
    return charge.amount / TARIFF_MONTHS_PER_YEAR


def monthly_bills(
    grid_kw: list[float], calendar: BillingCalendar, tariff: TariffBody
) -> list[MonthBill]:
    """One bill per calendar month of the profile (partial months billed for their slots, with a
    full month's fixed charge)."""
    energy = tariff.energy
    monthly_energy_tiers = energy is not None and all(
        tier.unit in TARIFF_MONTHLY_ENERGY_TIER_UNITS for tiers in energy.periods for tier in tiers
    )
    bills: list[MonthBill] = []
    for month in calendar.months:
        bill = MonthBill(label=month.label)
        fuel = (
            energy.fuel_adjustments_monthly[month.month_of_year]
            if energy is not None and energy.fuel_adjustments_monthly
            else 0.0
        )
        imported_kwh = 0.0
        for index in range(month.first, month.end):
            power = grid_kw[index]
            bill.peak_kw = max(bill.peak_kw, power)
            if calendar.demand_period is not None:
                period = calendar.demand_period[index]
                if power > bill.period_peaks_kw.get(period, 0.0):
                    bill.period_peaks_kw[period] = power
            kwh = power * SIZING_SLOT_HOURS
            if energy is None or calendar.energy_period is None:
                continue
            tier = _tier_at(
                energy.periods[calendar.energy_period[index]], imported_kwh, monthly_energy_tiers
            )
            if kwh > 0:
                bill.energy_cost += kwh * (tier.price + fuel)
                imported_kwh += kwh
            else:
                sell = tier.sell if tier.sell is not None else tariff.export_price_per_kwh
                bill.energy_cost += kwh * sell  # kwh < 0: a credit
        if tariff.demand is not None:
            bill.demand_cost = sum(
                tiered_cost(peak, tariff.demand.periods[period])
                for period, peak in bill.period_peaks_kw.items()
            )
        if tariff.flat_demand is not None:
            tiers = tariff.flat_demand.periods[tariff.flat_demand.months[month.month_of_year]]
            bill.flat_demand_cost = tiered_cost(max(bill.peak_kw, 0.0), tiers)
        bill.fixed_cost = _fixed_for_month(tariff.fixed_charge, month.days_in_month)
        minimum = _fixed_for_month(tariff.minimum_charge, month.days_in_month)
        bill.minimum_top_up = max(minimum - bill.total, 0.0)
        bills.append(bill)
    return bills


def annual_fixed_cost(tariff: TariffBody) -> float:
    charge = tariff.fixed_charge
    if charge is None:
        return 0.0
    if charge.per == "day":
        return charge.amount * TARIFF_DAYS_PER_YEAR
    if charge.per == "month":
        return charge.amount * TARIFF_MONTHS_PER_YEAR
    return charge.amount


def has_demand_charges(tariff: TariffBody) -> bool:
    def priced(periods: list[list[RateTier]]) -> bool:
        return any(tier.price > 0 for tiers in periods for tier in tiers)

    return (tariff.demand is not None and priced(tariff.demand.periods)) or (
        tariff.flat_demand is not None and priced(tariff.flat_demand.periods)
    )
