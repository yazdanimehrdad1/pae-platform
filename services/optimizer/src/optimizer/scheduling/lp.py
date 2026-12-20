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
and compiled once (`_template`, cached) with every number a cvxpy parameter, and a solve only
sets the parameters. The demand periods' slots are 0/1 masks, since they shift as the horizon
rolls. A lock per template keeps concurrent solves (worker threads) from sharing parameters.
"""
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false, reportMissingTypeStubs=false

import threading
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import cvxpy as cp
import numpy as np
from numpy.typing import NDArray

from optimizer.constants.scheduling import (
    SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH,
    SCHEDULING_CYCLING_TIE_BREAK_PER_KWH,
    SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH,
    SCHEDULING_LP_SOLVER,
    SCHEDULING_LP_TEMPLATE_CACHE_SIZE,
    SCHEDULING_POWER_TOLERANCE_KW,
    SCHEDULING_SLOT_HOURS,
)
from optimizer.scheduling.settle import settle
from optimizer.schemas.scheduling import Schedule, ScheduleProblem
from optimizer.utils.exceptions import SchedulingSolveError

POLICY_NAME = "lp_mpc"
_SOLVED = {cp.OPTIMAL, cp.OPTIMAL_INACCURATE}


def _clean(values: NDArray[np.float64]) -> list[float]:
    """Solver output as floats, with numerical noise rounded to zero."""
    return [0.0 if abs(value) < SCHEDULING_POWER_TOLERANCE_KW else float(value) for value in values]


@dataclass(frozen=True)
class _Shape:
    """What fixes the LP's structure; everything else is a parameter."""

    slots: int
    battery_count: int
    has_import_limit: bool
    has_export_limit: bool
    demand_period_count: int


@dataclass
class _Template:
    """One compiled LP shape: its parameters to set and its variables to read."""

    lp: Any
    parameters: dict[str, Any]
    curtailed: Any
    charge: Any
    discharge: Any
    lock: threading.Lock = field(default_factory=threading.Lock)


@lru_cache(maxsize=SCHEDULING_LP_TEMPLATE_CACHE_SIZE)
def _template(shape: _Shape) -> _Template:
    slots, count, periods = shape.slots, shape.battery_count, shape.demand_period_count
    hours = SCHEDULING_SLOT_HOURS
    parameters: dict[str, Any] = {
        "load": cp.Parameter(slots),
        "pv": cp.Parameter(slots, nonneg=True),
        "import_price": cp.Parameter(slots),
        "export_price": cp.Parameter(slots),
    }

    grid_import = cp.Variable(slots, nonneg=True)
    grid_export = cp.Variable(slots, nonneg=True)
    curtailed = cp.Variable(slots, nonneg=True)
    import_excess = cp.Variable(slots, nonneg=True)

    constraints: list[Any] = [curtailed <= parameters["pv"]]
    cost_terms: list[Any] = [
        hours
        * (parameters["import_price"] @ grid_import - parameters["export_price"] @ grid_export),
        SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH * hours * cp.sum(import_excess),
        SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH * hours * cp.sum(curtailed),
    ]

    battery_total: Any = 0
    charge: Any = None
    discharge: Any = None
    if count:
        for name in ("power", "charge_efficiency", "discharge_loss", "min_kwh", "max_kwh"):
            parameters[name] = cp.Parameter((count, 1), nonneg=True)
        parameters["initial_soc"] = cp.Parameter(count, nonneg=True)
        parameters["degradation"] = cp.Parameter(nonneg=True)
        parameters["terminal_value"] = cp.Parameter(nonneg=True)
        charge = cp.Variable((count, slots), nonneg=True)
        discharge = cp.Variable((count, slots), nonneg=True)
        soc = cp.Variable((count, slots + 1))
        constraints += [
            soc[:, 0] == parameters["initial_soc"],
            soc[:, 1:]
            == soc[:, :-1]
            + hours
            * (
                cp.multiply(parameters["charge_efficiency"], charge)
                - cp.multiply(parameters["discharge_loss"], discharge)
            ),
            soc >= parameters["min_kwh"],
            soc <= parameters["max_kwh"],
            charge + discharge <= parameters["power"],
        ]
        battery_total = cp.sum(discharge, axis=0) - cp.sum(charge, axis=0)
        cost_terms += [
            parameters["degradation"] * hours * cp.sum(discharge),
            SCHEDULING_CYCLING_TIE_BREAK_PER_KWH * hours * cp.sum(charge + discharge),
            -parameters["terminal_value"] * cp.sum(soc[:, slots]),
        ]

    # Power balance at the point of interconnection.
    constraints.append(
        grid_import - grid_export
        == parameters["load"] - (parameters["pv"] - curtailed) - battery_total
    )
    if shape.has_import_limit:
        parameters["import_limit"] = cp.Parameter(nonneg=True)
        constraints.append(grid_import <= parameters["import_limit"] + import_excess)
    else:
        constraints.append(import_excess == 0)
    if shape.has_export_limit:
        parameters["export_limit"] = cp.Parameter(nonneg=True)
        constraints.append(grid_export <= parameters["export_limit"])

    # Demand charges: each period's peak is at least the month-to-date peak and every import in
    # its slots (mask 1); the schedule pays only for the increase. The constant -rate x before is
    # left out of the objective: it doesn't move the optimum, and `settle` does the costing.
    if periods:
        parameters["period_mask"] = cp.Parameter((periods, slots), nonneg=True)
        parameters["period_before"] = cp.Parameter(periods, nonneg=True)
        parameters["period_rate"] = cp.Parameter(periods, nonneg=True)
        peak = cp.Variable(periods)
        constraints.append(peak >= parameters["period_before"])
        constraints += [
            peak[index] >= cp.multiply(parameters["period_mask"][index], grid_import)
            for index in range(periods)
        ]
        cost_terms.append(parameters["period_rate"] @ peak)

    return _Template(
        lp=cp.Problem(cp.Minimize(cp.sum(cp.hstack(cost_terms))), constraints),
        parameters=parameters,
        curtailed=curtailed,
        charge=charge,
        discharge=discharge,
    )


def _values(problem: ScheduleProblem) -> dict[str, Any]:
    """The parameter values for this problem, by the template's parameter names."""
    batteries = problem.batteries
    periods = problem.tariff.demand_periods
    slots = len(problem.load_kw)

    def column(values: list[float]) -> NDArray[np.float64]:
        return np.array(values, dtype=np.float64).reshape(-1, 1)

    values: dict[str, Any] = {
        "load": np.array(problem.load_kw, dtype=np.float64),
        "pv": np.array(problem.pv_kw, dtype=np.float64),
        "import_price": np.array(problem.tariff.import_price_per_kwh, dtype=np.float64),
        "export_price": np.array(problem.tariff.export_price_per_kwh, dtype=np.float64),
    }
    if batteries:
        values |= {
            "power": column([battery.power_kw for battery in batteries]),
            "charge_efficiency": column([battery.charge_efficiency for battery in batteries]),
            "discharge_loss": column([1 / battery.discharge_efficiency for battery in batteries]),
            "min_kwh": column([battery.min_kwh for battery in batteries]),
            "max_kwh": column([battery.max_kwh for battery in batteries]),
            "initial_soc": np.array(problem.initial_soc_kwh, dtype=np.float64),
            "degradation": problem.degradation_cost_per_kwh,
            "terminal_value": problem.terminal_energy_value_per_kwh,
        }
    if problem.limits.import_limit_kw is not None:
        values["import_limit"] = problem.limits.import_limit_kw
    if problem.limits.export_limit_kw is not None:
        values["export_limit"] = problem.limits.export_limit_kw
    if periods:
        mask = np.zeros((len(periods), slots), dtype=np.float64)
        for index, period in enumerate(periods):
            mask[index, list(period.slot_indices)] = 1.0
        values |= {
            "period_mask": mask,
            "period_before": np.array(
                [problem.month_to_date_peaks_kw.get(period.key, 0.0) for period in periods],
                dtype=np.float64,
            ),
            "period_rate": np.array(
                [period.rate_per_kw_month for period in periods], dtype=np.float64
            ),
        }
    return values


def solve_lp(problem: ScheduleProblem) -> Schedule:
    template = _template(
        _Shape(
            slots=len(problem.load_kw),
            battery_count=len(problem.batteries),
            has_import_limit=problem.limits.import_limit_kw is not None,
            has_export_limit=problem.limits.export_limit_kw is not None,
            demand_period_count=len(problem.tariff.demand_periods),
        )
    )
    with template.lock:
        for name, value in _values(problem).items():
            template.parameters[name].value = value
        try:
            template.lp.solve(solver=SCHEDULING_LP_SOLVER)
        except cp.SolverError as error:
            raise SchedulingSolveError(f"the dispatch LP failed: {error}") from error
        if template.lp.status not in _SOLVED:
            raise SchedulingSolveError(f"the dispatch LP ended {template.lp.status}")

        battery_kw: list[list[float]] = []
        if template.charge is not None:
            net = np.asarray(template.discharge.value, dtype=np.float64) - np.asarray(
                template.charge.value, dtype=np.float64
            )
            battery_kw = [_clean(row) for row in net]
        pv_curtailed = _clean(np.asarray(template.curtailed.value, dtype=np.float64))
    return settle(problem, POLICY_NAME, battery_kw, pv_curtailed)
