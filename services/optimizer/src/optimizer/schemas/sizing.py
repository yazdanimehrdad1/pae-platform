"""BESS sizing: what a study holds (entered by the user), what the checklist says is missing, and
what a run produces. Every input is optional while the study is a draft: the checklist says what
is still needed, and a run refuses until nothing is missing."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from optimizer.constants.sizing import (
    SIZING_MANUAL_MAX_SAMPLES,
    SIZING_MAX_CANDIDATES,
    SIZING_MAX_HISTORY_DAYS,
)


class InputModel(BaseModel):
    """Inputs refuse unknown fields, so a typo isn't silently ignored."""

    model_config = ConfigDict(extra="forbid")


# --- the load profile: where the site's grid import comes from ---


class HistorianComponent(InputModel):
    """One backend-ot point (W, kW or MW) added into the profile. sign = -1 subtracts it, e.g.
    PV generation from a gross load, or a meter that reads import as negative."""

    device_id: int
    point_id: int
    label: str = Field(default="", max_length=200)
    sign: Literal[1, -1] = 1


class HistorianProfileSource(InputModel):
    """Read the profile from backend-ot's historian: the sum of the components, as 15-minute
    means, over [start, end)."""

    kind: Literal["historian"] = "historian"
    site_id: int
    components: list[HistorianComponent] = Field(min_length=1, max_length=10)
    start: datetime
    end: datetime

    @model_validator(mode="after")
    def _window(self) -> "HistorianProfileSource":
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise ValueError("start and end need a UTC offset")
        if self.end <= self.start:
            raise ValueError("end must be after start")
        if (self.end - self.start).days > SIZING_MAX_HISTORY_DAYS:
            raise ValueError(f"at most {SIZING_MAX_HISTORY_DAYS} days of history per study")
        return self


class ManualSample(InputModel):
    time: datetime
    kw: float


class ManualProfileSource(InputModel):
    """A profile the user entered (e.g. an uploaded CSV of time, kW): net grid import in kW,
    resampled to 15-minute means."""

    kind: Literal["manual"] = "manual"
    samples: list[ManualSample] = Field(min_length=2, max_length=SIZING_MANUAL_MAX_SAMPLES)

    @model_validator(mode="after")
    def _aware(self) -> "ManualProfileSource":
        if any(sample.time.tzinfo is None for sample in self.samples):
            raise ValueError("every sample time needs a UTC offset")
        return self


ProfileSource = Annotated[HistorianProfileSource | ManualProfileSource, Field(discriminator="kind")]


# --- the assumptions the user enters ---


class PeakShavingTariff(InputModel):
    """The bill a peak-shaving battery changes: a demand charge on each month's highest
    15-minute import, and a flat energy price (the battery's losses cost energy)."""

    demand_charge_per_kw_month: float = Field(ge=0)
    energy_price_per_kwh: float = Field(ge=0)
    export_price_per_kwh: float = Field(default=0, ge=0)


class BatteryAssumptions(InputModel):
    round_trip_efficiency_pct: float = Field(default=88, gt=50, le=100)
    min_soc_pct: float = Field(default=10, ge=0, lt=100)
    max_soc_pct: float = Field(default=95, gt=0, le=100)
    energy_cost_per_kwh: float = Field(ge=0)
    power_cost_per_kw: float = Field(ge=0)
    fixed_cost: float = Field(default=0, ge=0)
    annual_om_pct_of_capex: float = Field(default=1.5, ge=0, le=50)
    annual_capacity_fade_pct: float = Field(default=2, ge=0, le=20)

    @model_validator(mode="after")
    def _soc_window(self) -> "BatteryAssumptions":
        if self.min_soc_pct >= self.max_soc_pct:
            raise ValueError("min_soc_pct must be below max_soc_pct")
        return self


class FinanceAssumptions(InputModel):
    lifetime_years: int = Field(default=15, ge=1, le=40)
    discount_rate_pct: float = Field(default=8, ge=0, le=50)


class SizeCandidates(InputModel):
    """The power and energy sizes to try (every pair). Empty = suggested from the profile."""

    power_kw: list[Annotated[float, Field(gt=0)]] = Field(
        default_factory=list[float], max_length=20
    )
    energy_kwh: list[Annotated[float, Field(gt=0)]] = Field(
        default_factory=list[float], max_length=20
    )

    @model_validator(mode="after")
    def _limit(self) -> "SizeCandidates":
        if bool(self.power_kw) != bool(self.energy_kwh):
            raise ValueError("give both power_kw and energy_kwh, or neither (suggested)")
        if len(self.power_kw) * len(self.energy_kwh) > SIZING_MAX_CANDIDATES:
            raise ValueError(f"at most {SIZING_MAX_CANDIDATES} power x energy pairs")
        return self


class StudyInputs(InputModel):
    objective: Literal["peak_shaving"] = "peak_shaving"
    # IANA zone the billing months are in. Empty: the site's (historian) or UTC (manual).
    timezone: str | None = Field(default=None, max_length=64)
    load: ProfileSource | None = None
    tariff: PeakShavingTariff | None = None
    battery: BatteryAssumptions | None = None
    finance: FinanceAssumptions | None = None
    candidates: SizeCandidates = Field(default_factory=SizeCandidates)


# --- the checklist: what the study still needs ---

ChecklistStatus = Literal["ok", "missing", "warning"]


class ChecklistItem(BaseModel):
    key: str
    label: str
    status: ChecklistStatus
    detail: str


class Checklist(BaseModel):
    ready: bool  # nothing missing: the study can run (warnings don't block)
    items: list[ChecklistItem]


# --- results ---


class DataQuality(BaseModel):
    start: datetime
    end: datetime
    days: float
    slots: int
    missing_slots: int
    missing_pct: float
    peak_kw: float
    mean_kw: float
    import_kwh: float
    warnings: list[str]


class CandidateResult(BaseModel):
    power_kw: float
    energy_kwh: float
    capex: float
    annual_demand_savings: float
    annual_energy_cost_change: float  # positive = the battery's losses cost more energy
    annual_om_cost: float
    first_year_net_savings: float
    npv: float
    simple_payback_years: float | None  # None: never pays back
    cycles_per_year: float
    average_peak_reduction_kw: float


class MonthResult(BaseModel):
    month: str  # YYYY-MM in the study's time zone
    original_peak_kw: float
    shaved_peak_kw: float
    demand_savings: float


class DayProfile(BaseModel):
    """One day of the best candidate's dispatch (the day of the highest original peak)."""

    date: str
    times: list[datetime]
    original_kw: list[float]
    shaved_kw: list[float]
    battery_kw: list[float]  # + discharge, - charge
    soc_pct: list[float]


class SizingResult(BaseModel):
    ran_at: datetime
    objective: Literal["peak_shaving"]
    timezone: str
    candidates_suggested: bool
    data_quality: DataQuality
    candidates: list[CandidateResult]
    best_index: int  # the highest NPV (see notes when even that one is negative)
    best_months: list[MonthResult]
    best_peak_day: DayProfile | None
    notes: list[str]


# --- studies ---


class StudySummary(BaseModel):
    id: int
    name: str
    site_id: int | None
    created_at: datetime
    updated_at: datetime
    ran_at: datetime | None


class Study(BaseModel):
    id: int
    name: str
    site_id: int | None
    inputs: StudyInputs
    result: SizingResult | None
    created_at: datetime
    updated_at: datetime
