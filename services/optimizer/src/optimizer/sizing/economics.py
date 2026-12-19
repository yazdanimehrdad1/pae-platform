"""What a candidate size is worth: the bill it saves and its NPV over the battery's life."""

from dataclasses import dataclass

from optimizer.constants.sizing import SIZING_SLOT_HOURS
from optimizer.schemas.sizing import (
    BatteryAssumptions,
    CandidateResult,
    FinanceAssumptions,
    MonthResult,
    PeakShavingTariff,
)
from optimizer.sizing.peak_shaving import Dispatch, MonthSlice

DAYS_PER_YEAR = 365.25
MONTHS_PER_YEAR = 12


@dataclass(frozen=True)
class Valuation:
    candidate: CandidateResult
    months: list[MonthResult]


def energy_cost(grid_kw: list[float], tariff: PeakShavingTariff) -> float:
    cost = 0.0
    for power in grid_kw:
        energy = power * SIZING_SLOT_HOURS
        cost += (
            energy * tariff.energy_price_per_kwh
            if energy > 0
            else energy * tariff.export_price_per_kwh
        )
    return cost


def capex(power_kw: float, energy_kwh: float, battery: BatteryAssumptions) -> float:
    return (
        energy_kwh * battery.energy_cost_per_kwh
        + power_kw * battery.power_cost_per_kw
        + battery.fixed_cost
    )


def value_candidate(
    load_kw: list[float],
    months: list[MonthSlice],
    result: Dispatch,
    power_kw: float,
    energy_kwh: float,
    tariff: PeakShavingTariff,
    battery: BatteryAssumptions,
    finance: FinanceAssumptions,
) -> Valuation:
    days = len(load_kw) * SIZING_SLOT_HOURS / 24
    month_results: list[MonthResult] = []
    weighted_demand_savings = 0.0
    month_weights = 0.0
    peak_reductions: list[float] = []
    for month in months:
        original_peak = max(max(load_kw[month.first : month.end]), 0.0)
        shaved_peak = max(max(result.grid_kw[month.first : month.end]), 0.0)
        savings = (original_peak - shaved_peak) * tariff.demand_charge_per_kw_month
        month_results.append(
            MonthResult(
                month=month.label,
                original_peak_kw=original_peak,
                shaved_peak_kw=shaved_peak,
                demand_savings=savings,
            )
        )
        # A partly covered month counts for the share of it the data covers.
        weight = min((month.end - month.first) * SIZING_SLOT_HOURS / 24 / month.days_in_month, 1.0)
        weighted_demand_savings += savings * weight
        month_weights += weight
        peak_reductions.append(original_peak - shaved_peak)

    annual_demand_savings = (
        weighted_demand_savings / month_weights * MONTHS_PER_YEAR if month_weights else 0.0
    )
    annualize = DAYS_PER_YEAR / days if days else 0.0
    annual_energy_change = (
        energy_cost(result.grid_kw, tariff) - energy_cost(load_kw, tariff)
    ) * annualize
    investment = capex(power_kw, energy_kwh, battery)
    om_cost = investment * battery.annual_om_pct_of_capex / 100
    gross_savings = annual_demand_savings - annual_energy_change
    first_year_net = gross_savings - om_cost

    rate = finance.discount_rate_pct / 100
    fade = battery.annual_capacity_fade_pct / 100
    npv = -investment
    for year in range(1, finance.lifetime_years + 1):
        cash_flow = gross_savings * (1 - fade) ** (year - 1) - om_cost
        npv += cash_flow / (1 + rate) ** year

    usable_kwh = energy_kwh * (battery.max_soc_pct - battery.min_soc_pct) / 100
    discharged_kwh = sum(power for power in result.battery_kw if power > 0) * SIZING_SLOT_HOURS
    cycles_per_year = discharged_kwh / usable_kwh * annualize if usable_kwh else 0.0

    candidate = CandidateResult(
        power_kw=power_kw,
        energy_kwh=energy_kwh,
        capex=investment,
        annual_demand_savings=annual_demand_savings,
        annual_energy_cost_change=annual_energy_change,
        annual_om_cost=om_cost,
        first_year_net_savings=first_year_net,
        npv=npv,
        simple_payback_years=investment / first_year_net if first_year_net > 0 else None,
        cycles_per_year=cycles_per_year,
        average_peak_reduction_kw=(
            sum(peak_reductions) / len(peak_reductions) if peak_reductions else 0.0
        ),
    )
    return Valuation(candidate=candidate, months=month_results)
