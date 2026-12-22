"""What a year of grid exchange means for the site's limits: energy and hours over the import
limit, PV wasted at the export limit, self-consumption, whether the limits are met, and why a
size fell short (at full power, or empty / full). Pure."""

from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from typing import Literal

from optimizer.constants.sizing import (
    SIZING_CURTAILMENT_TOLERANCE_PCT,
    SIZING_PEAK_TARGET_TOLERANCE_KW,
    SIZING_POWER_LIMIT_TOLERANCE_KW,
    SIZING_SLOT_HOURS,
)
from optimizer.schemas.sizing import GridLimits, Shortfall, SiteOutcome, SizeVerdict
from optimizer.sizing.dispatch import BatterySpec, Dispatch


def import_excess_kw(grid_kw: float, limits: GridLimits | None) -> float:
    if limits is None or limits.import_limit_kw is None:
        return 0.0
    return max(0.0, grid_kw - limits.import_limit_kw)


def has_limits(limits: GridLimits | None) -> bool:
    return limits is not None and (
        limits.import_limit_kw is not None or limits.export_limit_kw is not None
    )


def worst_day(values_kw: Sequence[float], day_labels: Sequence[str]) -> str | None:
    """The day with the most energy in `values_kw` (None when it is all zero)."""
    per_day: defaultdict[str, float] = defaultdict(float)
    for value, label in zip(values_kw, day_labels, strict=True):
        if value > 0:
            per_day[label] += value
    return max(per_day, key=per_day.__getitem__) if per_day else None


def site_outcome(
    run: Dispatch,
    pv_kw: Sequence[float] | None,
    limits: GridLimits | None,
    day_labels: Sequence[str],
    year_scale: float,
) -> SiteOutcome:
    """`year_scale`: days per year / days of data (energies and hours are per year)."""
    hours = SIZING_SLOT_HOURS * year_scale
    grid = run.grid_kw
    import_kwh = sum(value for value in grid if value > 0) * hours
    export_kwh = -sum(value for value in grid if value < 0) * hours

    import_limit = limits.import_limit_kw if limits is not None else None
    over_kwh: float | None = None
    over_hours: float | None = None
    worst: str | None = None
    if import_limit is not None:
        excess = [import_excess_kw(value, limits) for value in grid]
        over_kwh = sum(excess) * hours
        over_hours = (
            sum(1 for value in grid if value > import_limit + SIZING_PEAK_TARGET_TOLERANCE_KW)
            * hours
        )
        worst = worst_day(excess, day_labels)

    pv_kwh: float | None = None
    curtailed_kwh: float | None = None
    curtailed_pct: float | None = None
    self_consumption: float | None = None
    if pv_kw is not None:
        pv_kwh = sum(pv_kw) * hours
        curtailed_kwh = sum(run.curtailed_kw) * hours
        curtailed_pct = 100 * curtailed_kwh / pv_kwh if pv_kwh > 0 else 0.0
        used = pv_kwh - export_kwh - curtailed_kwh
        self_consumption = 100 * max(used, 0.0) / pv_kwh if pv_kwh > 0 else 0.0

    meets: bool | None = None
    if has_limits(limits) and limits is not None:
        import_ok = over_hours is None or over_hours == 0
        export_ok = (
            limits.export_limit_kw is None
            or curtailed_pct is None
            or curtailed_pct <= limits.allowed_pv_curtailment_pct + SIZING_CURTAILMENT_TOLERANCE_PCT
        )
        meets = import_ok and export_ok

    return SiteOutcome(
        peak_import_kw=max(max(grid, default=0.0), 0.0),
        grid_import_kwh=import_kwh,
        grid_export_kwh=export_kwh,
        import_over_limit_kwh=over_kwh,
        import_over_limit_hours=over_hours,
        worst_import_day=worst,
        pv_kwh=pv_kwh,
        pv_curtailed_kwh=curtailed_kwh,
        pv_curtailed_pct=curtailed_pct,
        self_consumption_pct=self_consumption,
        meets_limits=meets,
    )


def _shortfall(
    over_kw: Sequence[float],
    causes: Sequence[Literal["power", "energy"]],
    times: Sequence[datetime],
    day_labels: Sequence[str],
    year_scale: float,
) -> Shortfall | None:
    """`over_kw`: per slot, kW over the limit (0: within it); `causes`: what stopped the
    battery in each slot."""
    slots = [
        index for index, value in enumerate(over_kw) if value > SIZING_PEAK_TARGET_TOLERANCE_KW
    ]
    if not slots:
        return None
    hours = SIZING_SLOT_HOURS * year_scale
    worst = max(slots, key=over_kw.__getitem__)
    per_day: defaultdict[str, float] = defaultdict(float)
    for index in slots:
        per_day[day_labels[index]] += over_kw[index] * SIZING_SLOT_HOURS
    day = max(per_day, key=per_day.__getitem__)
    return Shortfall(
        hours_power=sum(1 for index in slots if causes[index] == "power") * hours,
        hours_energy=sum(1 for index in slots if causes[index] == "energy") * hours,
        worst_time=times[worst],
        worst_kw=over_kw[worst],
        worst_cause=causes[worst],
        worst_day=day,
        worst_day_kwh=per_day[day],
    )


def size_verdict(
    run: Dispatch,
    spec: BatterySpec,
    limits: GridLimits | None,
    outcome: SiteOutcome,
    times: Sequence[datetime],
    day_labels: Sequence[str],
    year_scale: float,
) -> SizeVerdict | None:
    """Why one size meets the limits or not (None without limits). The dispatch takes all the
    power and charge it can at a limit, so a slot over it had the battery at full power, or
    empty (import) / full (export)."""
    if not has_limits(limits) or limits is None:
        return None
    full_power = spec.power_kw - SIZING_POWER_LIMIT_TOLERANCE_KW
    import_over = [import_excess_kw(value, limits) for value in run.grid_kw]
    import_causes: list[Literal["power", "energy"]] = [
        "power" if battery >= full_power else "energy" for battery in run.battery_kw
    ]
    export_causes: list[Literal["power", "energy"]] = [
        "power" if -battery >= full_power else "energy" for battery in run.battery_kw
    ]
    # Slots where the site alone would import over the limit (net load = grid + battery there):
    # the battery's discharge in them all goes to holding the limit.
    peak_slots = (
        [
            index
            for index, (grid, battery) in enumerate(zip(run.grid_kw, run.battery_kw, strict=True))
            if grid + battery > limits.import_limit_kw + SIZING_PEAK_TARGET_TOLERANCE_KW
        ]
        if limits.import_limit_kw is not None
        else []
    )
    hold_days: defaultdict[str, float] = defaultdict(float)
    for index in peak_slots:
        hold_days[day_labels[index]] += max(run.battery_kw[index], 0.0) * SIZING_SLOT_HOURS
    hold_day = max(hold_days, key=hold_days.__getitem__) if hold_days else None
    # Slots where the site alone would export over the limit (net = grid - curtailed + battery):
    # the battery's charging in them keeps PV from being wasted.
    overflow_slots = (
        [
            index
            for index in range(len(run.grid_kw))
            if run.grid_kw[index] - run.curtailed_kw[index] + run.battery_kw[index]
            < -limits.export_limit_kw - SIZING_PEAK_TARGET_TOLERANCE_KW
        ]
        if limits.export_limit_kw is not None
        else []
    )
    store_days: defaultdict[str, float] = defaultdict(float)
    for index in overflow_slots:
        store_days[day_labels[index]] += max(-run.battery_kw[index], 0.0) * SIZING_SLOT_HOURS
    store_day = max(store_days, key=store_days.__getitem__) if store_days else None
    return SizeVerdict(
        meets_limits=bool(outcome.meets_limits),
        import_shortfall=(
            _shortfall(import_over, import_causes, times, day_labels, year_scale)
            if limits.import_limit_kw is not None
            else None
        ),
        curtailment_shortfall=(
            _shortfall(run.curtailed_kw, export_causes, times, day_labels, year_scale)
            if limits.export_limit_kw is not None
            else None
        ),
        hold_peak_kw=(
            max(max(run.battery_kw[index], 0.0) for index in peak_slots) if peak_slots else None
        ),
        hold_day=hold_day,
        hold_day_kwh=hold_days[hold_day] if hold_day is not None else None,
        deliverable_kwh=spec.usable_kwh * spec.one_way_efficiency,
        store_peak_kw=(
            max(max(-run.battery_kw[index], 0.0) for index in overflow_slots)
            if overflow_slots
            else None
        ),
        store_day=store_day,
        store_day_kwh=store_days[store_day] if store_day is not None else None,
        storable_kwh=spec.usable_kwh / spec.one_way_efficiency,
    )
