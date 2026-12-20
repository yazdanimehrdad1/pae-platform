"""What a year of grid exchange means for the site's limits: energy and hours over the import
limit, PV wasted at the export limit, self-consumption, and whether the limits are met. Pure."""

from collections import defaultdict
from collections.abc import Sequence

from optimizer.constants.sizing import (
    SIZING_CURTAILMENT_TOLERANCE_PCT,
    SIZING_PEAK_TARGET_TOLERANCE_KW,
    SIZING_SLOT_HOURS,
)
from optimizer.schemas.sizing import GridLimits, SiteOutcome
from optimizer.sizing.dispatch import Dispatch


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
