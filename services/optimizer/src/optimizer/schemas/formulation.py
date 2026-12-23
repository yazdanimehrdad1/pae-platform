"""The problem behind a result, written out for an engineer: what is decided, what is minimised
or chosen, and every constraint, each with its general form and with the actual numbers.

Two problems use it: the EMS's dispatch LP at one re-plan of a backtest
(`POST /api/scheduling/formulation`) and the sizing tool's search over sizes
(`GET /api/sizing/studies/{id}/formulation`). Expressions are plain text with Unicode maths
(Σ, ≤, ∀) and the code's own names, so a line can be found in the source."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from optimizer.schemas.backtest import BacktestRequest
from optimizer.schemas.scheduling import LpSolveStatus


class FormulationParameter(BaseModel):
    """A number the problem is built from (one value: per-slot or per-battery values are in
    their own tables)."""

    symbol: str
    meaning: str
    value: float | None  # None: not set for this problem (e.g. no export limit)
    unit: str


class FormulationVariable(BaseModel):
    """What the solver decides."""

    symbol: str
    meaning: str
    unit: str
    domain: str  # e.g. "≥ 0", "free"
    count: int  # how many scalar decisions (e.g. slots x batteries)


class FormulationTerm(BaseModel):
    """One part of the objective: its general form, the same with numbers, what it does and,
    when known, its value at the solution."""

    name: str
    expression: str
    with_values: str
    description: str
    value: float | None
    unit: str


class ConstraintInstance(BaseModel):
    """One row of a constraint with every number filled in. `slot` / `battery` say which row
    (None: the constraint isn't per slot / per battery)."""

    slot: int | None
    battery: str | None
    text: str


class FormulationConstraint(BaseModel):
    name: str
    expression: str  # the general form, e.g. "soc[b,t] ≤ max_kwh[b]   ∀ b, t"
    scope: str  # e.g. "each battery and slot"
    description: str
    instances: list[ConstraintInstance]


class LpSlotSeries(BaseModel):
    """The per-slot parameters of the horizon, in slot order (slot t starts at times[t])."""

    times: list[datetime]
    load_kw: list[float]
    pv_kw: list[float]
    import_price_per_kwh: list[float]
    export_price_per_kwh: list[float]


class LpBattery(BaseModel):
    """One battery's parameters, as the LP uses them."""

    name: str
    power_kw: float
    energy_kwh: float
    min_kwh: float
    max_kwh: float
    charge_efficiency: float
    discharge_efficiency: float
    initial_soc_kwh: float


class LpDemandPeriod(BaseModel):
    """A demand charge for one billing month: the slots of the horizon it covers, the peak
    already set this month before the horizon, and its rate."""

    symbol: str  # p0, p1, ...
    charge: str  # e.g. "flat_demand", "demand:2" (the tariff's TOU demand period 2)
    billing_month: str  # YYYY-MM
    rate_per_kw: float
    month_to_date_peak_kw: float
    slots: list[int]


class OptimalityCheck(BaseModel):
    """One piece of the solver's evidence that its answer is the global minimum."""

    name: str
    value: float | None  # None: the solver didn't report it
    limit: float  # passes at or below this
    passed: bool | None  # None: not reported, so not checked
    meaning: str


class SimultaneousSlot(BaseModel):
    """A slot where the answer charges and discharges one battery at once."""

    battery: str
    slot: int
    charge_kw: float
    discharge_kw: float


class LpOptimality(BaseModel):
    """Whether this re-plan's answer is proven the global minimum of its LP, and whether the LP
    is exact here (no battery charges and discharges in the same slot)."""

    status: LpSolveStatus
    solver: str
    iterations: int | None
    solver_objective: float  # what the solver minimised, $ (without the constant terms)
    proven_optimal: bool
    checks: list[OptimalityCheck]
    relaxation_exact: bool
    simultaneous: list[SimultaneousSlot]
    explanation: list[str]


class LpFormulation(BaseModel):
    """The EMS dispatch LP solved at one re-plan of a backtest's on-site run (persistence
    forecast), with the parameters it was given and its solution's objective."""

    solve_index: int  # 0-based: which re-plan of the run
    solve_count: int  # re-plans in the run
    solve_start: datetime  # the first slot of this horizon
    resolve_every_minutes: int
    slot_hours: float
    slot_count: int
    timezone: str
    solver: str
    summary: list[str]  # what the problem is, in a few sentences
    objective: list[FormulationTerm]
    objective_value: float  # at the solution, $ (as the LP prices it)
    parameters: list[FormulationParameter]
    batteries: list[LpBattery]
    demand_periods: list[LpDemandPeriod]
    series: LpSlotSeries
    # The whole run's actual load, PV and prices: the context around this re-plan's horizon.
    run_series: LpSlotSeries
    variables: list[FormulationVariable]
    constraints: list[FormulationConstraint]
    optimality: LpOptimality
    notes: list[str]


class FormulationRequest(BacktestRequest):
    """A backtest's inputs and which of its re-plans to write out (0: the first)."""

    solve_index: int = Field(default=0, ge=0)


class SizingCandidateRow(BaseModel):
    """One size in the search: the decision, and what the selection reads from its year."""

    index: int
    power_kw: float
    energy_kwh: float
    meets_limits: bool | None
    capex: float | None
    npv: float | None
    self_consumption_pct: float | None
    average_peak_reduction_kw: float


class SizingSelectionStep(BaseModel):
    """One step of how the result's size is chosen, with which candidates it applied to."""

    rule: str
    applies: bool
    detail: str


class SizingFormulation(BaseModel):
    """The sizing tool's problem as it is: a search over (power, energy) pairs, each simulated
    over the year with fixed dispatch rules, and a selection rule over their outcomes. Not an
    optimization solver: the 'constraints' are the dispatch rules each slot follows."""

    study_id: int
    study_name: str
    ran_at: datetime
    timezone: str
    slot_hours: float
    slot_count: int
    mode: Literal["shave_peaks", "hold_limit", "hold_limit_pv_first", "self_consumption"]
    summary: list[str]
    decision: str  # the decision set, e.g. "(P, E) ∈ {100, 200} kW × {200, 400} kWh"
    candidate_basis: str
    candidates: list[SizingCandidateRow]
    selection: list[SizingSelectionStep]
    selected_index: int  # the size the result features
    parameters: list[FormulationParameter]  # the shared ones and the featured size's
    constraints: list[FormulationConstraint]  # the dispatch rules, for the featured size
    notes: list[str]


@dataclass(frozen=True)
class FeaturedSize:
    """The featured size's numbers for the sizing formulation, as `dispatch.BatterySpec`
    derives them."""

    power_kw: float
    energy_kwh: float
    min_kwh: float
    max_kwh: float
    round_trip: float

    @property
    def one_way(self) -> float:
        return self.round_trip**0.5
