"""C1: the economic dispatch LP, solved once per horizon (the rolling horizon calls it again every
slot or few slots, `receding_horizon.py`).

Minimises, over the horizon:
  import energy cost - export revenue
  + each demand charge's rate x how far the schedule raises that month's peak
  + degradation cost per kWh discharged
  + a high price on import above the site's import limit (soft: load must still be served)
  - the value of the energy left in the batteries at the end.

Subject to the power balance at the point of interconnection, battery power and SOC limits,
charge/discharge efficiencies, PV curtailment up to the available PV, and the export limit.
PV self-consumption needs no rule: it pays whenever import costs more than export earns.

It is a pure LP (no binaries): simultaneous charge and discharge only loses energy, so the optimum
avoids it whenever losses or degradation cost anything. cvxpy has no type stubs, hence the pyright
relaxations for this module only.

Speed: a rolling horizon solves the same shape of LP hundreds of times, so each shape is built
and compiled once (`_compiled_dispatch_lp`, cached) with every number a cvxpy parameter, and a
solve only sets the parameters (`_set_parameters`). The demand periods' slots are 0/1 masks,
since they shift as the horizon rolls. A lock per compiled LP keeps concurrent solves (worker
threads) from sharing parameters.
"""
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false, reportMissingTypeStubs=false

import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import cvxpy as cp
import numpy as np
from highspy import HighsInfo
from numpy.typing import NDArray

from optimizer.constants.scheduling import (
    SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH,
    SCHEDULING_CYCLING_TIE_BREAK_PER_KWH,
    SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH,
    SCHEDULING_LP_SOLVER,
    SCHEDULING_LP_TEMPLATE_CACHE_SIZE,
    SCHEDULING_LP_WARM_START,
    SCHEDULING_POWER_TOLERANCE_KW,
    SCHEDULING_SLOT_HOURS,
)
from optimizer.scheduling.settle import settle
from optimizer.schemas.scheduling import (
    Schedule,
    ScheduleProblem,
    SimultaneousUse,
    SolvedLp,
    SolverReport,
)
from optimizer.utils.exceptions import SchedulingSolveError

POLICY_NAME = "lp_mpc"
_SOLVED = {cp.OPTIMAL, cp.OPTIMAL_INACCURATE}


def _clean(values: NDArray[np.float64]) -> list[float]:
    """Solver output as floats, with numerical noise rounded to zero."""
    return [0.0 if abs(value) < SCHEDULING_POWER_TOLERANCE_KW else float(value) for value in values]


@dataclass(frozen=True)
class _DispatchLpShape:
    """What fixes the LP's structure; everything else is a parameter."""

    slots: int
    battery_count: int
    has_import_limit: bool
    has_export_limit: bool
    demand_period_count: int


@dataclass(frozen=True)
class _SiteParameters:
    """Per slot: the site's load and PV (kW) and the energy prices ($/kWh)."""

    load_kw: cp.Parameter
    pv_kw: cp.Parameter
    import_price: cp.Parameter
    export_price: cp.Parameter


@dataclass(frozen=True)
class _BatteryParameters:
    """Per battery (column vectors, one row each), then the costs every battery shares."""

    power_kw: cp.Parameter
    charge_efficiency: cp.Parameter
    discharge_loss: cp.Parameter  # 1 / discharge efficiency: kWh out of the SOC per kWh delivered
    min_kwh: cp.Parameter
    max_kwh: cp.Parameter
    initial_soc_kwh: cp.Parameter
    degradation_cost_per_kwh: cp.Parameter
    terminal_value_per_kwh: cp.Parameter


@dataclass(frozen=True)
class _DemandParameters:
    """Per demand period: which slots it covers (0/1), its month-to-date peak and its rate."""

    slot_mask: cp.Parameter
    month_to_date_peak_kw: cp.Parameter
    rate_per_kw: cp.Parameter


@dataclass
class _DispatchLp:
    """One compiled LP shape: its parameters to set and its variables to read. A group is None
    when the shape has no such part (no batteries, no limit, no demand charge)."""

    problem: cp.Problem
    site: _SiteParameters
    battery: _BatteryParameters | None
    import_limit_kw: cp.Parameter | None
    export_limit_kw: cp.Parameter | None
    demand: _DemandParameters | None
    curtailed: cp.Variable
    charge: cp.Variable | None
    discharge: cp.Variable | None
    lock: threading.Lock = field(default_factory=threading.Lock)


@lru_cache(maxsize=SCHEDULING_LP_TEMPLATE_CACHE_SIZE)
def _compiled_dispatch_lp(shape: _DispatchLpShape) -> _DispatchLp:
    """Builds the LP for this shape once; later solves of the same shape reuse it."""
    slots, count, periods = shape.slots, shape.battery_count, shape.demand_period_count
    hours = SCHEDULING_SLOT_HOURS
    site = _SiteParameters(
        load_kw=cp.Parameter(slots),
        pv_kw=cp.Parameter(slots, nonneg=True),
        import_price=cp.Parameter(slots),
        export_price=cp.Parameter(slots),
    )

    grid_import = cp.Variable(slots, nonneg=True)
    grid_export = cp.Variable(slots, nonneg=True)
    curtailed = cp.Variable(slots, nonneg=True)
    import_excess = cp.Variable(slots, nonneg=True)

    constraints: list[Any] = [curtailed <= site.pv_kw]
    cost_terms: list[Any] = [
        hours * (site.import_price @ grid_import - site.export_price @ grid_export),
        SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH * hours * cp.sum(import_excess),
        SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH * hours * cp.sum(curtailed),
    ]

    battery: _BatteryParameters | None = None
    battery_total: Any = 0
    charge: cp.Variable | None = None
    discharge: cp.Variable | None = None
    if count:
        battery = _BatteryParameters(
            power_kw=cp.Parameter((count, 1), nonneg=True),
            charge_efficiency=cp.Parameter((count, 1), nonneg=True),
            discharge_loss=cp.Parameter((count, 1), nonneg=True),
            min_kwh=cp.Parameter((count, 1), nonneg=True),
            max_kwh=cp.Parameter((count, 1), nonneg=True),
            initial_soc_kwh=cp.Parameter(count, nonneg=True),
            degradation_cost_per_kwh=cp.Parameter(nonneg=True),
            terminal_value_per_kwh=cp.Parameter(nonneg=True),
        )
        charge = cp.Variable((count, slots), nonneg=True)
        discharge = cp.Variable((count, slots), nonneg=True)
        soc = cp.Variable((count, slots + 1))
        constraints += [
            soc[:, 0] == battery.initial_soc_kwh,
            soc[:, 1:]
            == soc[:, :-1]
            + hours
            * (
                cp.multiply(battery.charge_efficiency, charge)
                - cp.multiply(battery.discharge_loss, discharge)
            ),
            soc >= battery.min_kwh,
            soc <= battery.max_kwh,
            charge + discharge <= battery.power_kw,
        ]
        battery_total = cp.sum(discharge, axis=0) - cp.sum(charge, axis=0)
        cost_terms += [
            battery.degradation_cost_per_kwh * hours * cp.sum(discharge),
            SCHEDULING_CYCLING_TIE_BREAK_PER_KWH * hours * cp.sum(charge + discharge),
            -battery.terminal_value_per_kwh * cp.sum(soc[:, slots]),
        ]

    # Power balance at the point of interconnection.
    constraints.append(
        grid_import - grid_export == site.load_kw - (site.pv_kw - curtailed) - battery_total
    )
    import_limit_kw: cp.Parameter | None = None
    if shape.has_import_limit:
        import_limit_kw = cp.Parameter(nonneg=True)
        constraints.append(grid_import <= import_limit_kw + import_excess)
    else:
        constraints.append(import_excess == 0)
    export_limit_kw: cp.Parameter | None = None
    if shape.has_export_limit:
        export_limit_kw = cp.Parameter(nonneg=True)
        constraints.append(grid_export <= export_limit_kw)

    # Demand charges: each period's peak is at least the month-to-date peak and every import in
    # its slots (mask 1); the schedule pays only for the increase. The constant -rate x before is
    # left out of the objective: it doesn't move the optimum, and `settle` does the costing.
    demand: _DemandParameters | None = None
    if periods:
        demand = _DemandParameters(
            slot_mask=cp.Parameter((periods, slots), nonneg=True),
            month_to_date_peak_kw=cp.Parameter(periods, nonneg=True),
            rate_per_kw=cp.Parameter(periods, nonneg=True),
        )
        peak = cp.Variable(periods)
        constraints.append(peak >= demand.month_to_date_peak_kw)
        constraints += [
            peak[index] >= cp.multiply(demand.slot_mask[index], grid_import)
            for index in range(periods)
        ]
        cost_terms.append(demand.rate_per_kw @ peak)

    return _DispatchLp(
        problem=cp.Problem(cp.Minimize(cp.sum(cp.hstack(cost_terms))), constraints),
        site=site,
        battery=battery,
        import_limit_kw=import_limit_kw,
        export_limit_kw=export_limit_kw,
        demand=demand,
        curtailed=curtailed,
        charge=charge,
        discharge=discharge,
    )


def _array(values: Sequence[float]) -> NDArray[np.float64]:
    return np.array(values, dtype=np.float64)


def _column(values: Sequence[float]) -> NDArray[np.float64]:
    """One value per battery, as the (batteries, 1) column the battery parameters are."""
    return _array(values).reshape(-1, 1)


def _set_parameters(dispatch_lp: _DispatchLp, problem: ScheduleProblem) -> None:
    """Puts this problem's numbers into the compiled LP (its shape came from the same problem)."""
    site = dispatch_lp.site
    site.load_kw.value = _array(problem.load_kw)
    site.pv_kw.value = _array(problem.pv_kw)
    site.import_price.value = _array(problem.tariff.import_price_per_kwh)
    site.export_price.value = _array(problem.tariff.export_price_per_kwh)

    batteries = problem.batteries
    if dispatch_lp.battery is not None:
        battery = dispatch_lp.battery
        battery.power_kw.value = _column([unit.power_kw for unit in batteries])
        battery.charge_efficiency.value = _column([unit.charge_efficiency for unit in batteries])
        battery.discharge_loss.value = _column(
            [1 / unit.discharge_efficiency for unit in batteries]
        )
        battery.min_kwh.value = _column([unit.min_kwh for unit in batteries])
        battery.max_kwh.value = _column([unit.max_kwh for unit in batteries])
        battery.initial_soc_kwh.value = _array(problem.initial_soc_kwh)
        battery.degradation_cost_per_kwh.value = problem.degradation_cost_per_kwh
        battery.terminal_value_per_kwh.value = problem.terminal_energy_value_per_kwh

    if dispatch_lp.import_limit_kw is not None:
        dispatch_lp.import_limit_kw.value = problem.limits.import_limit_kw
    if dispatch_lp.export_limit_kw is not None:
        dispatch_lp.export_limit_kw.value = problem.limits.export_limit_kw

    periods = problem.tariff.demand_periods
    if dispatch_lp.demand is not None:
        mask = np.zeros((len(periods), len(problem.load_kw)), dtype=np.float64)
        for index, period in enumerate(periods):
            mask[index, list(period.slot_indices)] = 1.0
        dispatch_lp.demand.slot_mask.value = mask
        dispatch_lp.demand.month_to_date_peak_kw.value = _array(
            [problem.month_to_date_peaks_kw.get(period.key, 0.0) for period in periods]
        )
        dispatch_lp.demand.rate_per_kw.value = _array(
            [period.rate_per_kw_month for period in periods]
        )


def _shape_of(problem: ScheduleProblem) -> _DispatchLpShape:
    return _DispatchLpShape(
        slots=len(problem.load_kw),
        battery_count=len(problem.batteries),
        has_import_limit=problem.limits.import_limit_kw is not None,
        has_export_limit=problem.limits.export_limit_kw is not None,
        demand_period_count=len(problem.tariff.demand_periods),
    )


def compiled_constraint_count(problem: ScheduleProblem) -> int:
    """How many cvxpy constraint objects the LP for this problem has (`formulation.py` must
    describe exactly these)."""
    return len(_compiled_dispatch_lp(_shape_of(problem)).problem.constraints)


def solve_lp(problem: ScheduleProblem) -> Schedule:
    return solve_lp_reported(problem).schedule


def solve_lp_reported(problem: ScheduleProblem) -> SolvedLp:
    """The schedule, and the solver's report on it (the formulation page's optimality check)."""
    dispatch_lp = _compiled_dispatch_lp(_shape_of(problem))
    with dispatch_lp.lock:
        _set_parameters(dispatch_lp, problem)
        try:
            dispatch_lp.problem.solve(
                solver=SCHEDULING_LP_SOLVER, warm_start=SCHEDULING_LP_WARM_START
            )
        except cp.SolverError as error:
            raise SchedulingSolveError(f"the dispatch LP failed: {error}") from error
        if dispatch_lp.problem.status not in _SOLVED:
            raise SchedulingSolveError(f"the dispatch LP ended {dispatch_lp.problem.status}")

        battery_kw: list[list[float]] = []
        simultaneous: tuple[SimultaneousUse, ...] = ()
        if dispatch_lp.charge is not None and dispatch_lp.discharge is not None:
            charge = np.asarray(dispatch_lp.charge.value, dtype=np.float64)
            discharge = np.asarray(dispatch_lp.discharge.value, dtype=np.float64)
            battery_kw = [_clean(row) for row in discharge - charge]
            simultaneous = _simultaneous(charge, discharge)
        pv_curtailed = _clean(np.asarray(dispatch_lp.curtailed.value, dtype=np.float64))
        report = _report(dispatch_lp.problem, simultaneous)
    return SolvedLp(schedule=settle(problem, POLICY_NAME, battery_kw, pv_curtailed), report=report)


def _simultaneous(
    charge: NDArray[np.float64], discharge: NDArray[np.float64]
) -> tuple[SimultaneousUse, ...]:
    """Slots where a battery both charges and discharges (more than numerical noise)."""
    both = (charge > SCHEDULING_POWER_TOLERANCE_KW) & (discharge > SCHEDULING_POWER_TOLERANCE_KW)
    return tuple(
        SimultaneousUse(
            battery=int(battery),
            slot=int(slot),
            charge_kw=float(charge[battery, slot]),
            discharge_kw=float(discharge[battery, slot]),
        )
        for battery, slot in zip(*np.nonzero(both), strict=True)
    )


def _reported(value: float) -> float | None:
    """HiGHS writes -1 for a measure it didn't compute."""
    return None if value < 0 else float(value)


def _report(problem: cp.Problem, simultaneous: tuple[SimultaneousUse, ...]) -> SolverReport:
    stats = problem.solver_stats
    # cvxpy types extra_stats as a dict; HiGHS puts its HighsInfo there.
    extra_stats: object = stats.extra_stats
    highs_info = extra_stats if isinstance(extra_stats, HighsInfo) else None
    return SolverReport(
        status="optimal" if problem.status == cp.OPTIMAL else "optimal_inaccurate",
        solver=str(stats.solver_name),
        objective=float(np.asarray(problem.value, dtype=np.float64)),
        iterations=None if stats.num_iters is None else int(stats.num_iters),
        # highspy's stub (1.16) lacks primal_dual_objective_error; HighsInfo has it at runtime.
        primal_dual_gap=(
            None if highs_info is None else _reported(highs_info.primal_dual_objective_error)  # pyright: ignore[reportAttributeAccessIssue]
        ),
        max_primal_infeasibility=(
            None if highs_info is None else _reported(highs_info.max_primal_infeasibility)
        ),
        max_dual_infeasibility=(
            None if highs_info is None else _reported(highs_info.max_dual_infeasibility)
        ),
        simultaneous=simultaneous,
    )
