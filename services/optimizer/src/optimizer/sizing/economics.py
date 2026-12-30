"""What a candidate size is worth, when the study has the inputs for it: capex from the battery
costs, the bill it saves from the tariff (monthly bills without and with the battery), and with
both, O&M, NPV and payback over the battery's life. Plus the month-by-month view. Pure."""

from collections.abc import Sequence
from dataclasses import dataclass

from optimizer.constants.sizing import SIZING_SLOT_HOURS
from optimizer.constants.tariffs import TARIFF_DAYS_PER_YEAR, TARIFF_MONTHS_PER_YEAR
from optimizer.schemas.sizing import BatteryAssumptions, FinanceAssumptions, GridLimits, MonthResult
from optimizer.sizing.dispatch import Dispatch
from optimizer.sizing.outcome import import_excess_kw
from optimizer.tariffs.bill import BillingCalendar, MonthBill


@dataclass(frozen=True)
class AnnualBill:
    """A profile's bill scaled to a year: demand charges by the months covered (a partly covered
    month counts for its share), energy by the days covered."""

    energy: float
    demand: float  # time-of-use and flat

    @property
    def total(self) -> float:
        return self.energy + self.demand


@dataclass(frozen=True)
class Money:
    """A candidate's money results; each None when its inputs are missing."""

    capex: float | None = None
    annual_bill_after: float | None = None
    annual_demand_savings: float | None = None
    annual_energy_cost_change: float | None = None
    annual_om_cost: float | None = None
    first_year_net_savings: float | None = None
    npv: float | None = None
    simple_payback_years: float | None = None


def _month_weight(bill_days: float, days_in_month: float) -> float:
    return min(bill_days / days_in_month, 1.0)


def annual_bill(bills: list[MonthBill], calendar: BillingCalendar) -> AnnualBill:
    weighted_demand = 0.0
    weights = 0.0
    energy = 0.0
    slots = 0
    for bill, month in zip(bills, calendar.months, strict=True):
        weight = _month_weight(
            (month.end - month.first) * SIZING_SLOT_HOURS / 24, month.days_in_month
        )
        weighted_demand += (bill.demand_cost + bill.flat_demand_cost) * weight
        weights += weight
        energy += bill.energy_cost
        slots += month.end - month.first
    days = slots * SIZING_SLOT_HOURS / 24
    return AnnualBill(
        energy=energy * TARIFF_DAYS_PER_YEAR / days if days else 0.0,
        demand=weighted_demand / weights * TARIFF_MONTHS_PER_YEAR if weights else 0.0,
    )


def capex(power_kw: float, energy_kwh: float, battery: BatteryAssumptions) -> float | None:
    """The installed cost; None until both the energy and the power cost are entered."""
    if battery.energy_cost_per_kwh is None or battery.power_cost_per_kw is None:
        return None
    return (
        energy_kwh * battery.energy_cost_per_kwh
        + power_kw * battery.power_cost_per_kw
        + battery.fixed_cost
    )


def value_money(
    before: AnnualBill | None,
    after: AnnualBill | None,
    power_kw: float,
    energy_kwh: float,
    battery: BatteryAssumptions,
    finance: FinanceAssumptions,
) -> Money:
    investment = capex(power_kw, energy_kwh, battery)
    if before is None or after is None:
        return Money(capex=investment)
    demand_savings = before.demand - after.demand
    energy_change = after.energy - before.energy
    if investment is None:
        return Money(
            annual_bill_after=after.total,
            annual_demand_savings=demand_savings,
            annual_energy_cost_change=energy_change,
        )
    om_cost = investment * battery.annual_om_pct_of_capex / 100
    gross_savings = demand_savings - energy_change
    first_year_net = gross_savings - om_cost
    rate = finance.discount_rate_pct / 100
    fade = battery.annual_capacity_fade_pct / 100
    npv = -investment
    for year in range(1, finance.lifetime_years + 1):
        cash_flow = gross_savings * (1 - fade) ** (year - 1) - om_cost
        npv += cash_flow / (1 + rate) ** year
    return Money(
        capex=investment,
        annual_bill_after=after.total,
        annual_demand_savings=demand_savings,
        annual_energy_cost_change=energy_change,
        annual_om_cost=om_cost,
        first_year_net_savings=first_year_net,
        npv=npv,
        simple_payback_years=investment / first_year_net if first_year_net > 0 else None,
    )


def cycles_per_year(run: Dispatch, usable_kwh: float, year_scale: float) -> float:
    discharged_kwh = sum(power for power in run.battery_kw if power > 0) * SIZING_SLOT_HOURS
    return discharged_kwh / usable_kwh * year_scale if usable_kwh else 0.0


def month_results(
    calendar: BillingCalendar,
    baseline: Dispatch,
    run: Dispatch,
    limits: GridLimits | None,
    has_pv: bool,
    bills_before: Sequence[MonthBill] | None,
    bills_after: Sequence[MonthBill] | None,
) -> list[MonthResult]:
    results: list[MonthResult] = []
    import_limited = limits is not None and limits.import_limit_kw is not None
    for index, month in enumerate(calendar.months):
        span = slice(month.first, month.end)
        grid = run.grid_kw[span]
        old = bills_before[index] if bills_before is not None else None
        new = bills_after[index] if bills_after is not None else None
        results.append(
            MonthResult(
                month=month.label,
                original_peak_kw=max(max(baseline.grid_kw[span], default=0.0), 0.0),
                shaved_peak_kw=max(max(grid, default=0.0), 0.0),
                import_over_limit_kwh=(
                    sum(import_excess_kw(value, limits) for value in grid) * SIZING_SLOT_HOURS
                    if import_limited
                    else None
                ),
                pv_curtailed_kwh=(
                    sum(run.curtailed_kw[span]) * SIZING_SLOT_HOURS if has_pv else None
                ),
                demand_savings=(
                    (old.demand_cost + old.flat_demand_cost)
                    - (new.demand_cost + new.flat_demand_cost)
                    if old is not None and new is not None
                    else None
                ),
                energy_cost_before=old.energy_cost if old is not None else None,
                energy_cost_after=new.energy_cost if new is not None else None,
                bill_before=old.total if old is not None else None,
                bill_after=new.total if new is not None else None,
            )
        )
    return results
