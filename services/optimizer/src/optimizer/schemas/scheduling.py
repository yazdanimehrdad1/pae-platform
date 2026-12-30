"""EMS scheduling: the dispatch engine's inputs and outputs (frozen dataclasses on the 15-minute
slot grid). The tariff is a version from the tariff library (`schemas/tariffs.py`), the same one
sizing bills against, placed in the site's time zone.

Sign conventions: battery kW is + discharge / - charge; grid import and export are both >= 0.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from optimizer.schemas.tariffs import TariffBody
from optimizer.utils.exceptions import SchedulingInputError

# --- the tariff ---


@dataclass(frozen=True)
class SiteTariff:
    """A library tariff's body in the site's time zone (billing months and TOU hours are local)."""

    body: TariffBody
    timezone: str

    def __post_init__(self) -> None:
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise SchedulingInputError(f"unknown time zone {self.timezone!r}") from error

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


# --- the engine's inputs ---

# A demand charge in one billing month: (charge name, "YYYY-MM"), e.g. ("demand:1", "2026-07").
DemandPeriodKey = tuple[str, str]


@dataclass(frozen=True)
class DemandPeriod:
    """One demand charge in one billing month, over the horizon slots it covers."""

    charge_name: str
    billing_month: str  # YYYY-MM in the tariff's time zone
    rate_per_kw_month: float
    slot_indices: tuple[int, ...]

    @property
    def key(self) -> DemandPeriodKey:
        return (self.charge_name, self.billing_month)


@dataclass(frozen=True)
class SlotTariff:
    """A tariff expanded onto the horizon's slots."""

    import_price_per_kwh: tuple[float, ...]
    export_price_per_kwh: tuple[float, ...]
    demand_periods: tuple[DemandPeriod, ...]


@dataclass(frozen=True)
class BatteryUnit:
    """One BESS as the scheduler sees it: one power rating for charge and discharge."""

    asset_id: str
    power_kw: float
    energy_kwh: float
    min_soc_fraction: float
    max_soc_fraction: float
    charge_efficiency: float
    discharge_efficiency: float

    @property
    def min_kwh(self) -> float:
        return self.energy_kwh * self.min_soc_fraction

    @property
    def max_kwh(self) -> float:
        return self.energy_kwh * self.max_soc_fraction


@dataclass(frozen=True)
class SiteLimits:
    """Contracted limits at the point of interconnection. None = no limit. Import above the limit
    is a violation the schedule reports; export above it is curtailed PV."""

    import_limit_kw: float | None = None
    export_limit_kw: float | None = None


@dataclass(frozen=True)
class ScheduleProblem:
    """Everything one solve needs, over `len(load_kw)` slots from `start`.

    `month_to_date_peaks_kw` holds each demand period's peak already set before `start` (0 when
    absent): the schedule only pays for raising it. `terminal_energy_value_per_kwh` values the
    energy left in the batteries at the end, so a short horizon doesn't empty them for nothing.
    """

    start: datetime
    load_kw: tuple[float, ...]
    pv_kw: tuple[float, ...]  # available PV; the schedule may curtail it
    batteries: tuple[BatteryUnit, ...]
    initial_soc_kwh: tuple[float, ...]  # one per battery
    tariff: SlotTariff
    limits: SiteLimits = SiteLimits()
    month_to_date_peaks_kw: Mapping[DemandPeriodKey, float] = field(
        default_factory=dict[DemandPeriodKey, float]
    )
    degradation_cost_per_kwh: float = 0.0  # per kWh discharged
    terminal_energy_value_per_kwh: float = 0.0

    def __post_init__(self) -> None:
        slots = len(self.load_kw)
        if slots == 0:
            raise SchedulingInputError("the horizon has no slots")
        if self.start.tzinfo is None:
            raise SchedulingInputError("start needs a UTC offset")
        lengths = {
            "pv_kw": len(self.pv_kw),
            "import prices": len(self.tariff.import_price_per_kwh),
            "export prices": len(self.tariff.export_price_per_kwh),
        }
        for name, length in lengths.items():
            if length != slots:
                raise SchedulingInputError(f"{name} has {length} slots, load_kw has {slots}")
        if any(index >= slots for p in self.tariff.demand_periods for index in p.slot_indices):
            raise SchedulingInputError("a demand period points past the horizon")
        if any(value < 0 for value in self.pv_kw):
            raise SchedulingInputError("pv_kw can't be negative")
        if len(self.initial_soc_kwh) != len(self.batteries):
            raise SchedulingInputError("one initial state of charge per battery")
        for battery, soc in zip(self.batteries, self.initial_soc_kwh, strict=True):
            _check_battery(battery, soc)
        if self.degradation_cost_per_kwh < 0 or self.terminal_energy_value_per_kwh < 0:
            raise SchedulingInputError("degradation cost and terminal value can't be negative")


def _check_battery(battery: BatteryUnit, soc_kwh: float) -> None:
    if battery.power_kw <= 0 or battery.energy_kwh <= 0:
        raise SchedulingInputError(f"{battery.asset_id}: power and energy must be positive")
    if not 0 <= battery.min_soc_fraction < battery.max_soc_fraction <= 1:
        raise SchedulingInputError(f"{battery.asset_id}: need 0 <= min SOC < max SOC <= 1")
    if not (0 < battery.charge_efficiency <= 1 and 0 < battery.discharge_efficiency <= 1):
        raise SchedulingInputError(f"{battery.asset_id}: efficiencies are in (0, 1]")
    tolerance = 1e-9 * battery.energy_kwh
    if not battery.min_kwh - tolerance <= soc_kwh <= battery.max_kwh + tolerance:
        raise SchedulingInputError(
            f"{battery.asset_id}: state of charge {soc_kwh:g} kWh is outside "
            f"[{battery.min_kwh:g}, {battery.max_kwh:g}]"
        )


# --- the engine's outputs ---


@dataclass(frozen=True)
class CostBreakdown:
    """What a schedule costs over its slots (currency of the tariff). `total` is the bill change
    the schedule causes; `objective` also credits the energy left at the end."""

    import_energy: float
    export_revenue: float
    demand_charge_increase: float
    degradation: float
    terminal_energy_credit: float

    @property
    def total(self) -> float:
        return (
            self.import_energy
            - self.export_revenue
            + self.demand_charge_increase
            + self.degradation
        )

    @property
    def objective(self) -> float:
        return self.total - self.terminal_energy_credit


@dataclass(frozen=True)
class Schedule:
    """A dispatch over the problem's slots. Per-battery series are indexed [battery][slot]."""

    policy: str
    start: datetime
    battery_kw: tuple[tuple[float, ...], ...]  # + discharge / - charge
    soc_kwh: tuple[tuple[float, ...], ...]  # at the end of each slot
    grid_import_kw: tuple[float, ...]
    grid_export_kw: tuple[float, ...]
    pv_curtailed_kw: tuple[float, ...]
    import_limit_excess_kw: tuple[float, ...]
    demand_peaks_kw: Mapping[DemandPeriodKey, float]  # month-to-date peak after the horizon
    cost: CostBreakdown


@dataclass(frozen=True)
class ClosedLoopResult:
    """A rolling-horizon run against actual load and PV: what was really delivered, settled over
    the whole period, and how many times the policy was solved."""

    schedule: Schedule
    solve_count: int


# The runs a backtest compares; the API names them the same.
BacktestRunName = Literal[
    "no_battery", "rule_based", "lp_persistence", "lp_perfect_forecast", "perfect_hindsight"
]


@dataclass(frozen=True)
class BacktestRun:
    """One policy's run in a backtest, settled against the actual data. `bill_total` is the full
    bill of its grid profile (`tariffs/bill.py`: tiers, fixed and minimum charges included);
    `schedule.cost` is what the dispatch optimised (first tiers, the energy left credited)."""

    name: BacktestRunName
    schedule: Schedule
    solve_count: int
    bill_total: float


@dataclass(frozen=True)
class BacktestResult:
    """Every policy over the same scored period, in a fixed order: no battery, rule-based, the LP
    with the persistence forecast, the LP with a perfect forecast, perfect hindsight.

    Savings are against `no_battery`, on the bill (`bill_savings`) and on the dispatch objective
    (`savings`). `capture_fraction` is the share of perfect hindsight's
    savings the LP with the persistence forecast reaches. The LP's shortfall splits into
    `forecast_loss` (persistence vs perfect forecast, same controller) and `control_loss`
    (perfect forecast in a rolling horizon vs perfect hindsight). Costs compare on `objective`,
    which credits the energy left in the batteries at the end.
    """

    start: datetime
    slot_count: int
    notes: tuple[str, ...]
    no_battery: BacktestRun
    rule_based: BacktestRun
    lp_persistence: BacktestRun
    lp_perfect_forecast: BacktestRun
    perfect_hindsight: BacktestRun

    def bill_savings(self, run: BacktestRun) -> float:
        return self.no_battery.bill_total - run.bill_total

    def savings(self, run: BacktestRun) -> float:
        return self.no_battery.schedule.cost.objective - run.schedule.cost.objective

    @property
    def capture_fraction(self) -> float | None:
        best = self.savings(self.perfect_hindsight)
        return None if best <= 0 else self.savings(self.lp_persistence) / best

    @property
    def forecast_loss(self) -> float:
        return (
            self.lp_persistence.schedule.cost.objective
            - self.lp_perfect_forecast.schedule.cost.objective
        )

    @property
    def control_loss(self) -> float:
        return (
            self.lp_perfect_forecast.schedule.cost.objective
            - self.perfect_hindsight.schedule.cost.objective
        )


@dataclass(frozen=True)
class SimultaneousUse:
    """A slot where the LP's answer charges and discharges one battery at once (the LP has no
    on/off variable to forbid it); settling nets the two."""

    battery: int
    slot: int
    charge_kw: float
    discharge_kw: float


# The solver statuses a dispatch LP is accepted with (cvxpy's names).
LpSolveStatus = Literal["optimal", "optimal_inaccurate"]


@dataclass(frozen=True)
class SolverReport:
    """What the solver says about its answer. From HiGHS: the relative gap between the primal
    objective and the dual bound (0: no better answer exists), and the largest violations of
    the constraints (primal) and of the optimality conditions (dual). None: not reported."""

    status: LpSolveStatus
    solver: str
    objective: float  # the objective the solver minimised, $
    iterations: int | None
    primal_dual_gap: float | None
    max_primal_infeasibility: float | None
    max_dual_infeasibility: float | None
    simultaneous: tuple[SimultaneousUse, ...]


@dataclass(frozen=True)
class SolvedLp:
    """A dispatch LP's schedule and the solver's report on it."""

    schedule: Schedule
    report: SolverReport


@dataclass(frozen=True)
class ReplanProblem:
    """The LP one re-plan of the on-site run (persistence forecast) solved, its solution and
    the solver's report on it."""

    problem: ScheduleProblem
    solution: Schedule
    report: SolverReport
    solve_count: int
    run: ScheduleProblem  # the whole run with the actual load and PV (for context; not solved)


@dataclass(frozen=True)
class BacktestInputs:
    """A backtest request read into what the engine takes: the history (the backtest's days
    plus the warm-up day before them), the batteries and the tariff."""

    history_start: datetime
    load_kw: list[float]
    pv_kw: list[float]
    batteries: list[BatteryUnit]
    initial_soc_kwh: list[float]
    tariff: SiteTariff
    tariff_name: str
    limits: SiteLimits
    terminal_value: float
    horizon_slots: int
    resolve_every_slots: int
    notes: list[str]


@dataclass(frozen=True)
class SolveContext:
    """Where the problem sits in its run, for the page."""

    solve_index: int
    solve_count: int
    resolve_every_minutes: int
    timezone: str
