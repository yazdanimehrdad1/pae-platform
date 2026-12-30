"""The rolling horizon (receding-horizon MPC) in closed loop, as a field EMS runs it:

  every `resolve_every_slots`: forecast the next `horizon_slots`, solve the policy from the
  measured state of charge and the month-to-date demand peaks, apply the first slot(s) of the
  schedule to the *actual* load and PV (`plant.py`), and move on.

The forecast is a function, so the same loop runs a backtest (forecast with errors), a perfect
forecast (the forecast is the actual) or, later, live forecasts. The policy is a function too: the
rule-based baseline and the LP plug in the same way. `perfect_hindsight` is the benchmark: one LP
over the whole period with the actual data known in advance.
"""

from collections.abc import Callable, Sequence
from datetime import datetime

from optimizer.constants.scheduling import (
    SCHEDULING_DEFAULT_HORIZON_SLOTS,
    SCHEDULING_DEFAULT_RESOLVE_EVERY_SLOTS,
    SCHEDULING_MAX_HORIZON_SLOTS,
    SCHEDULING_SLOT,
)
from optimizer.scheduling.lp import solve_lp
from optimizer.scheduling.plant import apply_slot
from optimizer.scheduling.settle import settle
from optimizer.scheduling.tariff import expand_tariff
from optimizer.schemas.scheduling import (
    BatteryUnit,
    ClosedLoopResult,
    DemandPeriodKey,
    Schedule,
    ScheduleProblem,
    SiteLimits,
    SiteTariff,
)
from optimizer.utils.exceptions import SchedulingInputError

# (first slot index, slot count) -> (load kW, available PV kW) forecasts for those slots.
Forecaster = Callable[[int, int], tuple[Sequence[float], Sequence[float]]]
Policy = Callable[[ScheduleProblem], Schedule]


def full_period_problem(
    start: datetime,
    load_kw: Sequence[float],
    pv_kw: Sequence[float],
    batteries: Sequence[BatteryUnit],
    initial_soc_kwh: Sequence[float],
    tariff: SiteTariff,
    limits: SiteLimits,
    degradation_cost_per_kwh: float = 0.0,
    terminal_energy_value_per_kwh: float = 0.0,
) -> ScheduleProblem:
    """The whole period as one problem, with no demand peak set before it."""
    return ScheduleProblem(
        start=start,
        load_kw=tuple(load_kw),
        pv_kw=tuple(pv_kw),
        batteries=tuple(batteries),
        initial_soc_kwh=tuple(initial_soc_kwh),
        tariff=expand_tariff(tariff, start, len(load_kw)),
        limits=limits,
        degradation_cost_per_kwh=degradation_cost_per_kwh,
        terminal_energy_value_per_kwh=terminal_energy_value_per_kwh,
    )


def perfect_hindsight(problem: ScheduleProblem) -> Schedule:
    """The upper bound: the LP over the whole period with the actual data."""
    return solve_lp(problem)


def run_closed_loop(
    actual: ScheduleProblem,
    forecast: Forecaster,
    policy: Policy,
    tariff: SiteTariff,
    horizon_slots: int = SCHEDULING_DEFAULT_HORIZON_SLOTS,
    resolve_every_slots: int = SCHEDULING_DEFAULT_RESOLVE_EVERY_SLOTS,
) -> ClosedLoopResult:
    """Run `policy` over `actual` (a `full_period_problem` of the real load and PV), seeing only
    `forecast`. The horizon shrinks at the end of the period."""
    if not 1 <= horizon_slots <= SCHEDULING_MAX_HORIZON_SLOTS:
        raise SchedulingInputError(f"horizon_slots must be 1..{SCHEDULING_MAX_HORIZON_SLOTS}")
    if not 1 <= resolve_every_slots <= horizon_slots:
        raise SchedulingInputError("resolve_every_slots must be 1..horizon_slots")

    slot_count = len(actual.load_kw)
    periods_by_slot: list[list[DemandPeriodKey]] = [[] for _ in range(slot_count)]
    for period in actual.tariff.demand_periods:
        for index in period.slot_indices:
            periods_by_slot[index].append(period.key)

    soc = actual.initial_soc_kwh
    peaks: dict[DemandPeriodKey, float] = {}
    applied: list[list[float]] = [[] for _ in actual.batteries]
    curtailed: list[float] = []
    solve_count = 0
    policy_name = ""
    first = 0
    while first < slot_count:
        length = min(horizon_slots, slot_count - first)
        load_forecast, pv_forecast = forecast(first, length)
        slot_start = actual.start + SCHEDULING_SLOT * first
        schedule = policy(
            ScheduleProblem(
                start=slot_start,
                load_kw=tuple(load_forecast),
                pv_kw=tuple(max(value, 0.0) for value in pv_forecast),
                batteries=actual.batteries,
                initial_soc_kwh=soc,
                tariff=expand_tariff(tariff, slot_start, length),
                limits=actual.limits,
                month_to_date_peaks_kw=dict(peaks),
                degradation_cost_per_kwh=actual.degradation_cost_per_kwh,
                terminal_energy_value_per_kwh=actual.terminal_energy_value_per_kwh,
            )
        )
        solve_count += 1
        policy_name = schedule.policy
        for offset in range(min(resolve_every_slots, length)):
            index = first + offset
            load, pv = actual.load_kw[index], actual.pv_kw[index]
            outcome = apply_slot(
                actual.batteries,
                soc,
                [series[offset] for series in schedule.battery_kw],
                load,
                pv,
                actual.limits,
            )
            for series, delivered in zip(applied, outcome.battery_kw, strict=True):
                series.append(delivered)
            curtailed.append(outcome.pv_curtailed_kw)
            soc = outcome.soc_kwh
            grid_import = max(load - (pv - outcome.pv_curtailed_kw) - sum(outcome.battery_kw), 0)
            for key in periods_by_slot[index]:
                peaks[key] = max(peaks.get(key, 0.0), grid_import)
        first += min(resolve_every_slots, length)

    return ClosedLoopResult(
        schedule=settle(actual, f"closed_loop:{policy_name}", applied, curtailed),
        solve_count=solve_count,
    )
