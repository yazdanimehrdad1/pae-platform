"""Settle a dispatch: from battery setpoints and PV curtailment to states of charge, grid flows,
demand peaks and cost. Every policy's output goes through here, so they are costed the same way.

The battery setpoints are taken as delivered: the policies keep them inside the power and
state-of-charge limits (the closed loop clamps them first, `plant.py`).
"""

from collections.abc import Sequence

from optimizer.constants.scheduling import SCHEDULING_SLOT_HOURS
from optimizer.schemas.scheduling import (
    BatteryUnit,
    CostBreakdown,
    DemandPeriodKey,
    Schedule,
    ScheduleProblem,
)


def soc_after(battery: BatteryUnit, soc_kwh: float, battery_kw: float) -> float:
    """The state of charge after one slot at this setpoint (+ discharge / - charge)."""
    if battery_kw >= 0:
        return soc_kwh - battery_kw * SCHEDULING_SLOT_HOURS / battery.discharge_efficiency
    return soc_kwh - battery_kw * SCHEDULING_SLOT_HOURS * battery.charge_efficiency


def settle(
    problem: ScheduleProblem,
    policy: str,
    battery_kw: Sequence[Sequence[float]],
    pv_curtailed_kw: Sequence[float],
) -> Schedule:
    slots = len(problem.load_kw)
    soc_series: list[tuple[float, ...]] = []
    for battery, soc_kwh, setpoints in zip(
        problem.batteries, problem.initial_soc_kwh, battery_kw, strict=True
    ):
        series: list[float] = []
        for setpoint in setpoints:
            soc_kwh = soc_after(battery, soc_kwh, setpoint)
            series.append(soc_kwh)
        soc_series.append(tuple(series))

    grid_import: list[float] = []
    grid_export: list[float] = []
    for index in range(slots):
        battery_total = sum(setpoints[index] for setpoints in battery_kw)
        pv_used = problem.pv_kw[index] - pv_curtailed_kw[index]
        net_kw = problem.load_kw[index] - pv_used - battery_total
        grid_import.append(max(net_kw, 0.0))
        grid_export.append(max(-net_kw, 0.0))

    import_limit = problem.limits.import_limit_kw
    excess = tuple(
        0.0 if import_limit is None else max(value - import_limit, 0.0) for value in grid_import
    )

    peaks: dict[DemandPeriodKey, float] = dict(problem.month_to_date_peaks_kw)
    demand_increase = 0.0
    for period in problem.tariff.demand_periods:
        before = problem.month_to_date_peaks_kw.get(period.key, 0.0)
        after = max([before, *(grid_import[index] for index in period.slot_indices)])
        peaks[period.key] = after
        demand_increase += period.rate_per_kw_month * (after - before)

    tariff = problem.tariff
    discharged_kwh = sum(
        max(setpoint, 0.0) * SCHEDULING_SLOT_HOURS for series in battery_kw for setpoint in series
    )
    end_energy_kwh = sum(series[-1] for series in soc_series)
    cost = CostBreakdown(
        import_energy=SCHEDULING_SLOT_HOURS
        * sum(map(lambda kw, price: kw * price, grid_import, tariff.import_price_per_kwh)),
        export_revenue=SCHEDULING_SLOT_HOURS
        * sum(map(lambda kw, price: kw * price, grid_export, tariff.export_price_per_kwh)),
        demand_charge_increase=demand_increase,
        degradation=problem.degradation_cost_per_kwh * discharged_kwh,
        terminal_energy_credit=problem.terminal_energy_value_per_kwh * end_energy_kwh,
    )
    return Schedule(
        policy=policy,
        start=problem.start,
        battery_kw=tuple(tuple(series) for series in battery_kw),
        soc_kwh=tuple(soc_series),
        grid_import_kw=tuple(grid_import),
        grid_export_kw=tuple(grid_export),
        pv_curtailed_kw=tuple(pv_curtailed_kw),
        import_limit_excess_kw=excess,
        demand_peaks_kw=peaks,
        cost=cost,
    )
