"""The EMS backtest API: what a user asks for and what comes back.

A backtest replays a site's history: the load and PV (the same sources a sizing study uses), a
tariff version from the library, and the batteries. The scheduler re-plans every few minutes
over a rolling horizon, seeing only a day-ahead forecast (yesterday's same slot), and each policy
is compared with no battery and with perfect hindsight (scheduling/backtest.py).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from optimizer.constants.scheduling import (
    SCHEDULING_BACKTEST_DEFAULT_HORIZON_HOURS,
    SCHEDULING_BACKTEST_MAX_BATTERIES,
    SCHEDULING_BACKTEST_MAX_DAYS,
    SCHEDULING_BACKTEST_RESOLVE_MINUTES,
    SCHEDULING_MAX_HORIZON_SLOTS,
    SCHEDULING_SLOTS_PER_DAY,
)
from optimizer.schemas.sizing import ProfileSource, PvSource
from optimizer.schemas.tariffs import TariffRef

SLOT_MINUTES = 15
MAX_HORIZON_HOURS = SCHEDULING_MAX_HORIZON_SLOTS * SLOT_MINUTES // 60

BacktestRunName = Literal[
    "no_battery", "rule_based", "lp_persistence", "lp_perfect_forecast", "perfect_hindsight"
]


class BacktestInputModel(BaseModel):
    """Inputs refuse unknown fields, so a typo isn't silently ignored."""

    model_config = ConfigDict(extra="forbid")


class BacktestBattery(BacktestInputModel):
    """One BESS, in the sizing tool's terms. The round trip splits evenly between charge and
    discharge."""

    name: str = Field(default="BESS", min_length=1, max_length=100)
    power_kw: float = Field(gt=0)
    energy_kwh: float = Field(gt=0)
    round_trip_efficiency_pct: float = Field(default=88, gt=50, le=100)
    min_soc_pct: float = Field(default=10, ge=0, lt=100)
    max_soc_pct: float = Field(default=95, gt=0, le=100)
    initial_soc_pct: float | None = Field(
        default=None, ge=0, le=100, description="At the start of the warm-up day; None: midway"
    )

    @model_validator(mode="after")
    def _soc_window(self) -> "BacktestBattery":
        if self.min_soc_pct >= self.max_soc_pct:
            raise ValueError("min_soc_pct must be below max_soc_pct")
        initial = self.initial_soc_pct
        if initial is not None and not self.min_soc_pct <= initial <= self.max_soc_pct:
            raise ValueError("initial_soc_pct must be inside [min_soc_pct, max_soc_pct]")
        return self


class BacktestLimits(BacktestInputModel):
    """The connection's limits: import above the limit is reported, export above it curtailed."""

    import_limit_kw: float | None = Field(default=None, gt=0)
    export_limit_kw: float | None = Field(default=None, ge=0)


class BacktestRequest(BacktestInputModel):
    """Replay `days` days from `start` (the day before is the forecast's warm-up, so the load and
    PV must cover it too). A historian source's own window is replaced by that period."""

    load: ProfileSource
    pv: PvSource | None = None
    timezone: str | None = Field(
        default=None, max_length=64, description="Billing zone; None: the site's, else UTC"
    )
    tariff: TariffRef
    start: datetime = Field(description="The first replayed moment, on a 15-minute boundary")
    days: int = Field(default=7, ge=1, le=SCHEDULING_BACKTEST_MAX_DAYS)
    batteries: list[BacktestBattery] = Field(
        min_length=1, max_length=SCHEDULING_BACKTEST_MAX_BATTERIES
    )
    limits: BacktestLimits = Field(default_factory=BacktestLimits)
    degradation_cost_per_kwh: float = Field(default=0.0, ge=0, description="Per kWh discharged")
    horizon_hours: int = Field(
        default=SCHEDULING_BACKTEST_DEFAULT_HORIZON_HOURS, ge=1, le=MAX_HORIZON_HOURS
    )
    resolve_every_minutes: int = Field(default=60)

    @field_validator("start")
    @classmethod
    def _on_a_slot(cls, start: datetime) -> datetime:
        if start.tzinfo is None:
            raise ValueError("start needs a UTC offset")
        if start.minute % SLOT_MINUTES or start.second or start.microsecond:
            raise ValueError("start must be on a 15-minute boundary")
        return start

    @field_validator("resolve_every_minutes")
    @classmethod
    def _resolve_choice(cls, minutes: int) -> int:
        if minutes not in SCHEDULING_BACKTEST_RESOLVE_MINUTES:
            choices = ", ".join(str(choice) for choice in SCHEDULING_BACKTEST_RESOLVE_MINUTES)
            raise ValueError(f"resolve_every_minutes is one of {choices}")
        return minutes

    @model_validator(mode="after")
    def _resolve_within_horizon(self) -> "BacktestRequest":
        if self.resolve_every_minutes > self.horizon_hours * 60:
            raise ValueError("the plan must be re-solved at least once per horizon")
        return self

    @property
    def scored_slots(self) -> int:
        return self.days * SCHEDULING_SLOTS_PER_DAY


class BacktestCost(BaseModel):
    """What the dispatch optimised over the replayed days (first tiers; see the notes)."""

    import_energy: float
    export_revenue: float
    demand_charge_increase: float
    degradation: float
    terminal_energy_credit: float = Field(description="Energy left at the end, at its value")
    objective: float = Field(description="All of the above, the credit subtracted")


class BacktestRun(BaseModel):
    name: BacktestRunName
    label: str
    bill_total: float = Field(description="The tariff's full bill of the replayed days, $")
    bill_savings: float = Field(description="Against no battery, $")
    cost: BacktestCost
    solve_count: int
    import_kwh: float
    export_kwh: float
    peak_import_kw: float
    pv_curtailed_kwh: float
    discharged_kwh: float
    import_over_limit_kwh: float
    grid_kw: list[float] = Field(description="Per slot: + import / - export")
    battery_kw: list[float] = Field(description="Per slot, all batteries: + discharge / - charge")
    soc_pct: list[float] = Field(description="Per slot end, all batteries' energy / capacity")


class BacktestResponse(BaseModel):
    start: datetime
    slot_minutes: int = SLOT_MINUTES
    slot_count: int
    timezone: str
    tariff: TariffRef
    tariff_name: str
    load_kw: list[float]
    pv_kw: list[float]
    runs: list[BacktestRun] = Field(description="No battery first, perfect hindsight last")
    capture_pct: float | None = Field(
        description="Share of perfect hindsight's savings the forecast-driven LP reaches"
    )
    forecast_loss: float = Field(description="Cost of the forecast error to the LP, $")
    control_loss: float = Field(description="Cost of re-planning over a rolling horizon, $")
    notes: list[str]
