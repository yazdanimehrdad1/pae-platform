"""One sizing run: the site's year without a battery and with every candidate size, against
its grid limits, and in money when the study has a tariff and battery costs. Pure (no I/O, the
run time is passed in); CPU-bound, so the service runs it in a worker thread."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from optimizer.constants.sizing import (
    SIZING_FULL_YEAR_DAYS,
    SIZING_GAP_WARNING_FRACTION,
    SIZING_SLOT_HOURS,
    SIZING_SUGGESTED_DURATIONS_H,
    SIZING_SUGGESTED_LIMIT_ENERGY_FACTORS,
    SIZING_SUGGESTED_LIMIT_POWER_FACTORS,
    SIZING_SUGGESTED_MIN_DURATION_H,
    SIZING_SUGGESTED_POWER_FRACTIONS,
)
from optimizer.constants.tariffs import TARIFF_DAYS_PER_YEAR
from optimizer.schemas.sizing import (
    BatteryAssumptions,
    CandidateBasis,
    CandidateResult,
    DataQuality,
    DayProfile,
    FinanceAssumptions,
    GridLimits,
    SizeCandidates,
    SizingNeed,
    SizingResult,
    SizingTariff,
)
from optimizer.schemas.tariffs import TariffBody, TariffVersion
from optimizer.sizing.dispatch import (
    BatterySpec,
    Dispatch,
    DispatchRule,
    dispatch,
    pv_room_kwh,
    without_battery,
)
from optimizer.sizing.economics import (
    AnnualBill,
    annual_bill,
    cycles_per_year,
    month_results,
    value_money,
)
from optimizer.sizing.outcome import (
    has_limits,
    import_excess_kw,
    site_outcome,
    size_verdict,
    worst_day,
)
from optimizer.sizing.profile import Profile
from optimizer.tariffs.bill import (
    BillingCalendar,
    annual_fixed_cost,
    billing_calendar,
    has_demand_charges,
    monthly_bills,
)
from optimizer.utils.exceptions import SizingInputError


def _round_size(value: float) -> float:
    """Two significant figures: 137.4 -> 140, 0.734 -> 0.73."""
    if value <= 0:
        return value
    return float(f"{value:.2g}")


def _peak_fraction_pairs(peak_kw: float) -> list[tuple[float, float]]:
    pairs: list[tuple[float, float]] = []
    for fraction in SIZING_SUGGESTED_POWER_FRACTIONS:
        power = _round_size(peak_kw * fraction)
        for duration in SIZING_SUGGESTED_DURATIONS_H:
            pair = (power, _round_size(power * duration))
            if power > 0 and pair not in pairs:
                pairs.append(pair)
    return pairs


def _day_totals(values: Sequence[float], day_labels: Sequence[str]) -> dict[str, float]:
    """kWh per day of the positive `values` (kW per slot); days without any are left out."""
    per_day: dict[str, float] = {}
    for value, label in zip(values, day_labels, strict=True):
        if value > 0:
            per_day[label] = per_day.get(label, 0.0) + value * SIZING_SLOT_HOURS
    return per_day


def sizing_need(
    baseline: Dispatch,
    limits: GridLimits | None,
    battery: BatteryAssumptions,
    day_labels: Sequence[str],
) -> SizingNeed | None:
    """What the limits ask of a battery: power from the worst excess kW (import over the limit,
    or PV over the export limit), energy from the worst day's excess energy through the
    battery's losses and usable window. None when there are no limits or the site meets them."""
    if limits is None:
        return None
    import_over = [import_excess_kw(value, limits) for value in baseline.grid_kw]
    overflow = baseline.curtailed_kw
    power = max(max(import_over, default=0.0), max(overflow, default=0.0))
    if power <= 0:
        return None
    import_days = _day_totals(import_over, day_labels)
    pv_days = _day_totals(overflow, day_labels)
    import_worst = max(import_days, key=import_days.__getitem__) if import_days else None
    pv_worst = max(pv_days, key=pv_days.__getitem__) if pv_days else None
    one_way = (battery.round_trip_efficiency_pct / 100) ** 0.5
    usable = (battery.max_soc_pct - battery.min_soc_pct) / 100
    energy = (
        max(
            import_days[import_worst] / one_way if import_worst else 0.0,
            pv_days[pv_worst] * one_way if pv_worst else 0.0,
        )
        / usable
    )
    has_import_limit = limits.import_limit_kw is not None
    has_export_limit = limits.export_limit_kw is not None
    return SizingNeed(
        import_over_kw=max(import_over, default=0.0) if has_import_limit else None,
        import_over_days=len(import_days) if has_import_limit else None,
        import_worst_day=import_worst,
        import_worst_day_kwh=import_days[import_worst] if import_worst else None,
        pv_over_kw=max(overflow, default=0.0) if has_export_limit else None,
        pv_over_days=len(pv_days) if has_export_limit else None,
        pv_worst_day=pv_worst,
        pv_worst_day_kwh=pv_days[pv_worst] if pv_worst else None,
        power_kw=power,
        energy_kwh=max(energy, power * SIZING_SUGGESTED_MIN_DURATION_H),
    )


def limit_pairs(need: SizingNeed | None) -> list[tuple[float, float]]:
    """Sizes around what the limits need (empty when nothing is needed)."""
    if need is None:
        return []
    pairs: list[tuple[float, float]] = []
    for power_factor in SIZING_SUGGESTED_LIMIT_POWER_FACTORS:
        for energy_factor in SIZING_SUGGESTED_LIMIT_ENERGY_FACTORS:
            pair = (
                _round_size(need.power_kw * power_factor),
                _round_size(need.energy_kwh * energy_factor),
            )
            if pair not in pairs:
                pairs.append(pair)
    return pairs


def candidate_pairs(
    candidates: SizeCandidates, peak_kw: float, from_limits: list[tuple[float, float]]
) -> tuple[list[tuple[float, float]], CandidateBasis]:
    """The (power kW, energy kWh) pairs to try, and where they came from: the entered ones,
    else sizes around what the limits need, else shares of the peak."""
    if candidates.power_kw:
        pairs = [
            (power, energy) for power in candidates.power_kw for energy in candidates.energy_kwh
        ]
        return pairs, CandidateBasis(
            source="entered", power_factors=[], energy_factors=[], peak_fractions=[], durations_h=[]
        )
    if from_limits:
        return from_limits, CandidateBasis(
            source="limits",
            power_factors=list(SIZING_SUGGESTED_LIMIT_POWER_FACTORS),
            energy_factors=list(SIZING_SUGGESTED_LIMIT_ENERGY_FACTORS),
            peak_fractions=[],
            durations_h=[],
        )
    return _peak_fraction_pairs(peak_kw), CandidateBasis(
        source="peak",
        power_factors=[],
        energy_factors=[],
        peak_fractions=list(SIZING_SUGGESTED_POWER_FRACTIONS),
        durations_h=list(SIZING_SUGGESTED_DURATIONS_H),
    )


def data_quality(load: Profile, pv: Profile | None) -> DataQuality:
    values = load.values_kw
    slots = len(values)
    days = slots * SIZING_SLOT_HOURS / 24
    missing = load.missing_slots
    missing_pct = 100 * missing / slots if slots else 0.0
    warnings: list[str] = []
    if days < SIZING_FULL_YEAR_DAYS:
        warnings.append(f"Only {days:.0f} days of data: yearly results are extrapolated from them.")
    if missing / max(slots, 1) > SIZING_GAP_WARNING_FRACTION:
        warnings.append(
            f"{missing_pct:.1f}% of the 15-minute load slots had no reading and were interpolated."
        )
    pv_missing_pct: float | None = None
    if pv is not None:
        pv_missing_pct = 100 * pv.missing_slots / slots if slots else 0.0
        if pv.missing_slots / max(slots, 1) > SIZING_GAP_WARNING_FRACTION:
            warnings.append(
                f"The PV data doesn't reach {pv_missing_pct:.1f}% of the load's slots: they "
                "take the nearest PV reading."
            )
    return DataQuality(
        start=load.start,
        end=load.slot_start(slots),
        days=days,
        slots=slots,
        missing_slots=missing,
        missing_pct=missing_pct,
        peak_kw=max(values),
        mean_kw=sum(values) / slots,
        import_kwh=sum(value for value in values if value > 0) * SIZING_SLOT_HOURS,
        pv_missing_pct=pv_missing_pct,
        warnings=warnings,
    )


@dataclass(frozen=True)
class _Site:
    """The run's shared inputs, prepared once."""

    load: Profile
    net_kw: list[float]  # load - PV
    pv_kw: list[float] | None
    day_labels: list[str]  # local YYYY-MM-DD per slot
    calendar: BillingCalendar
    body: TariffBody | None
    limits: GridLimits | None
    rule: DispatchRule
    room_kwh: list[float] | None
    year_scale: float


def _spec(power_kw: float, energy_kwh: float, battery: BatteryAssumptions) -> BatterySpec:
    return BatterySpec(
        power_kw=power_kw,
        energy_kwh=energy_kwh,
        min_soc_fraction=battery.min_soc_pct / 100,
        max_soc_fraction=battery.max_soc_pct / 100,
        round_trip_efficiency=battery.round_trip_efficiency_pct / 100,
    )


def _run(site: _Site, spec: BatterySpec) -> Dispatch:
    return dispatch(site.net_kw, site.calendar.months, spec, site.rule, site.room_kwh)


def dispatch_rule(
    limits: GridLimits | None, body: TariffBody | None, has_pv: bool
) -> DispatchRule:
    """The dispatch mode a run uses (and its formulation describes)."""
    import_limit = limits.import_limit_kw if limits is not None else None
    export_limit = limits.export_limit_kw if limits is not None else None
    demand = body is not None and has_demand_charges(body)
    return DispatchRule(
        import_limit_kw=import_limit,
        export_limit_kw=export_limit,
        shave_peaks=demand or (import_limit is None and not has_pv),
        self_consumption=import_limit is None and not demand and has_pv,
        pv_first=has_pv,
    )


def _day(site: _Site, baseline: Dispatch, run: Dispatch, spec: BatterySpec) -> DayProfile | None:
    limits = site.limits
    date: str | None = None
    reason = ""
    if limits is not None and limits.import_limit_kw is not None:
        excess = [import_excess_kw(value, limits) for value in baseline.grid_kw]
        date = worst_day(excess, site.day_labels)
        reason = "The day with the most import over the limit without a battery."
    if (
        date is None
        and site.pv_kw is not None
        and limits is not None
        and limits.export_limit_kw is not None
    ):
        date = worst_day(baseline.curtailed_kw, site.day_labels)
        reason = "The day the export limit wastes the most PV without a battery."
    if date is None:
        values = baseline.grid_kw
        if not values:
            return None
        date = site.day_labels[max(range(len(values)), key=values.__getitem__)]
        reason = "The day of the highest grid import without a battery."
    indexes = [index for index, label in enumerate(site.day_labels) if label == date]
    return DayProfile(
        date=date,
        reason=reason,
        times=[site.load.slot_start(index) for index in indexes],
        original_kw=[baseline.grid_kw[index] for index in indexes],
        shaved_kw=[run.grid_kw[index] for index in indexes],
        battery_kw=[run.battery_kw[index] for index in indexes],
        soc_pct=[100 * run.soc_kwh[index] / spec.energy_kwh for index in indexes],
        pv_kw=[site.pv_kw[index] for index in indexes] if site.pv_kw is not None else None,
    )


def _pick(
    candidates: list[CandidateResult], limits: GridLimits | None
) -> tuple[int | None, Literal["capex", "size"] | None, int | None, int]:
    """(recommended, how it was picked, best NPV, featured) indexes."""
    recommended: int | None = None
    recommended_by: Literal["capex", "size"] | None = None
    if has_limits(limits):
        meeting = [index for index, item in enumerate(candidates) if item.outcome.meets_limits]
        if meeting:
            costs_known = all(candidates[index].capex is not None for index in meeting)
            recommended_by = "capex" if costs_known else "size"
            recommended = min(
                meeting,
                key=lambda index: (
                    (candidates[index].capex or 0.0, 0.0)
                    if costs_known
                    else (candidates[index].energy_kwh, candidates[index].power_kw)
                ),
            )
    priced = [index for index, item in enumerate(candidates) if item.npv is not None]
    best_npv = max(priced, key=lambda index: candidates[index].npv or 0.0) if priced else None
    if recommended is not None:
        return recommended, recommended_by, best_npv, recommended
    if best_npv is not None:
        return recommended, recommended_by, best_npv, best_npv
    if candidates[0].outcome.self_consumption_pct is not None:
        featured = max(
            range(len(candidates)),
            key=lambda index: candidates[index].outcome.self_consumption_pct or 0.0,
        )
    else:
        featured = max(
            range(len(candidates)), key=lambda index: candidates[index].average_peak_reduction_kw
        )
    return recommended, recommended_by, best_npv, featured


def _mode_note(rule: DispatchRule, demand: bool) -> str:
    if rule.self_consumption:
        return (
            "No import limit or demand charge to work for: the battery stores PV surplus and "
            "covers the load with it, and never charges from the grid."
        )
    if rule.import_limit_kw is not None and not rule.shave_peaks and rule.pv_first:
        return (
            f"The battery keeps the charge it needs to hold import at or below "
            f"{rule.import_limit_kw:g} kW over the next 24 hours (charging from the grid only for "
            "that) and uses the rest for PV: it stores surplus and covers the load with it."
        )
    if rule.import_limit_kw is not None and not rule.shave_peaks:
        return (
            f"The battery discharges only to hold import at or below {rule.import_limit_kw:g} kW;"
            " it doesn't also cycle for self-consumption."
        )
    if demand:
        limit = (
            f", never above the {rule.import_limit_kw:g} kW limit"
            if rule.import_limit_kw is not None
            else ""
        )
        return (
            "The tariff has demand charges: each month the battery holds import at the lowest "
            f"peak it can{limit}."
        )
    return (
        "No limits, PV or demand charge given: the battery shaves each month's peak as far as "
        "it can."
    )


def run_sizing(
    load: Profile,
    pv: Profile | None,
    timezone: str,
    tariff: TariffVersion | None,
    battery: BatteryAssumptions,
    finance: FinanceAssumptions,
    candidates: SizeCandidates,
    limits: GridLimits | None,
    ran_at: datetime,
    profile_notes: list[str] | None = None,
) -> SizingResult:
    zone = ZoneInfo(timezone)
    quality = data_quality(load, pv)
    pv_kw = [max(value, 0.0) for value in pv.values_kw] if pv is not None else None
    net_kw = (
        [value - generated for value, generated in zip(load.values_kw, pv_kw, strict=True)]
        if pv_kw is not None
        else list(load.values_kw)
    )
    if max(net_kw) <= 0 and pv_kw is None:
        raise SizingInputError(
            "the profile never imports power: there is nothing for a battery to do"
        )
    slots = len(net_kw)
    days = slots * SIZING_SLOT_HOURS / 24
    body = tariff.body if tariff is not None else None
    day_labels = [
        load.slot_start(index).astimezone(zone).date().isoformat() for index in range(slots)
    ]
    day_number: dict[str, int] = {}
    day_ids = [day_number.setdefault(label, len(day_number)) for label in day_labels]
    export_limit = limits.export_limit_kw if limits is not None else None
    site = _Site(
        load=load,
        net_kw=net_kw,
        pv_kw=pv_kw,
        day_labels=day_labels,
        calendar=billing_calendar(load.start, slots, zone, body),
        body=body,
        limits=limits,
        rule=dispatch_rule(limits, body, pv_kw is not None),
        room_kwh=pv_room_kwh(net_kw, day_ids, export_limit) if export_limit is not None else None,
        year_scale=TARIFF_DAYS_PER_YEAR / days,
    )

    baseline = without_battery(net_kw, export_limit)
    baseline_outcome = site_outcome(baseline, pv_kw, limits, day_labels, site.year_scale)
    bills_before = (
        monthly_bills(baseline.grid_kw, site.calendar, body) if body is not None else None
    )
    annual_before: AnnualBill | None = (
        annual_bill(bills_before, site.calendar) if bills_before is not None else None
    )

    need = sizing_need(baseline, limits, battery, day_labels) if has_limits(limits) else None
    peak = max(max(net_kw), max((-value for value in net_kw), default=0.0))
    pairs, basis = candidate_pairs(candidates, peak, limit_pairs(need))
    times = [load.slot_start(index) for index in range(slots)]

    results: list[CandidateResult] = []
    for power_kw, energy_kwh in pairs:
        spec = _spec(power_kw, energy_kwh, battery)
        run = _run(site, spec)
        annual_after: AnnualBill | None = None
        if body is not None:
            annual_after = annual_bill(
                monthly_bills(run.grid_kw, site.calendar, body), site.calendar
            )
        money = value_money(annual_before, annual_after, power_kw, energy_kwh, battery, finance)
        months = site.calendar.months
        reductions = [
            max(max(baseline.grid_kw[month.first : month.end]), 0.0)
            - max(max(run.grid_kw[month.first : month.end]), 0.0)
            for month in months
        ]
        outcome = site_outcome(run, pv_kw, limits, day_labels, site.year_scale)
        results.append(
            CandidateResult(
                power_kw=power_kw,
                energy_kwh=energy_kwh,
                outcome=outcome,
                verdict=size_verdict(
                    run, spec, limits, outcome, times, day_labels, site.year_scale
                ),
                cycles_per_year=cycles_per_year(run, spec.usable_kwh, site.year_scale),
                average_peak_reduction_kw=sum(reductions) / len(reductions) if reductions else 0.0,
                capex=money.capex,
                annual_bill_after=money.annual_bill_after,
                annual_demand_savings=money.annual_demand_savings,
                annual_energy_cost_change=money.annual_energy_cost_change,
                annual_om_cost=money.annual_om_cost,
                first_year_net_savings=money.first_year_net_savings,
                npv=money.npv,
                simple_payback_years=money.simple_payback_years,
            )
        )

    recommended, recommended_by, best_npv, featured = _pick(results, limits)
    featured_spec = _spec(results[featured].power_kw, results[featured].energy_kwh, battery)
    featured_run = _run(site, featured_spec)  # dispatched again: runs aren't kept, to save memory
    bills_after = (
        monthly_bills(featured_run.grid_kw, site.calendar, body) if body is not None else None
    )

    demand = body is not None and has_demand_charges(body)
    notes = [
        *(profile_notes or []),
        "Rule-based dispatch with perfect knowledge of the year: an upper bound on what a real "
        "controller achieves. The battery doesn't shift energy to cheaper hours.",
        _mode_note(site.rule, demand),
        *site.calendar.notes,
    ]
    if export_limit is not None:
        notes.append(
            "Grid and PV charging leave room for the PV that would go over the export limit "
            "later the same day."
        )
    if body is not None and not demand:
        notes.append("The tariff has no demand charge: peak shaving can only change energy cost.")
    if has_limits(limits):
        if baseline_outcome.meets_limits:
            notes.append("Without a battery the site already meets the limits.")
        elif recommended is None:
            notes.append("None of the sizes tried meets the limits: try larger sizes.")
    if body is None:
        notes.append("No tariff: no bill or savings.")
    if battery.energy_cost_per_kwh is None or battery.power_cost_per_kw is None:
        notes.append("No battery costs: no capex, NPV or payback.")
    if best_npv is not None and (results[best_npv].npv or 0.0) <= 0:
        notes.append("No size pays back over the lifetime (every NPV is negative).")

    return SizingResult(
        ran_at=ran_at,
        timezone=timezone,
        limits=limits,
        tariff=(
            SizingTariff(
                tariff_id=tariff.tariff_id,
                version=tariff.version,
                name=tariff.name,
                utility=tariff.body.utility,
                rate_name=tariff.body.rate_name,
            )
            if tariff is not None
            else None
        ),
        annual_bill_before=annual_before.total if annual_before is not None else None,
        annual_fixed_charges=annual_fixed_cost(body) if body is not None else None,
        data_quality=quality,
        baseline=baseline_outcome,
        candidates_suggested=basis.source != "entered",
        need=need,
        candidate_basis=basis,
        candidates=results,
        recommended_index=recommended,
        recommended_by=recommended_by,
        best_npv_index=best_npv,
        featured_index=featured,
        featured_months=month_results(
            site.calendar,
            baseline,
            featured_run,
            limits,
            pv_kw is not None,
            bills_before,
            bills_after,
        ),
        featured_day=_day(site, baseline, featured_run, featured_spec),
        notes=notes,
    )
