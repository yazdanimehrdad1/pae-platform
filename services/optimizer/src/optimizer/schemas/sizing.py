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
from optimizer.constants.typical_profiles import (
    TYPICAL_PROFILE_MAX_KW,
    TYPICAL_PROFILE_MAX_YEAR,
    TYPICAL_PROFILE_MIN_YEAR,
    TypicalLoadType,
)
from optimizer.constants.typical_pv import TYPICAL_PV_MAX_KWP, TypicalPvClimate
from optimizer.schemas.tariffs import TariffRef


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


class TypicalProfileSource(InputModel):
    """An estimated profile, for a site without metered data: a year of `load_type`'s typical
    shape (sizing/typical_profile.py), scaled so its lowest 15 minutes are min_kw and its highest
    max_kw. Only these values are stored; the year is generated again on every run."""

    kind: Literal["typical"] = "typical"
    load_type: TypicalLoadType
    min_kw: float = Field(ge=0, le=TYPICAL_PROFILE_MAX_KW)
    max_kw: float = Field(gt=0, le=TYPICAL_PROFILE_MAX_KW)
    year: int = Field(ge=TYPICAL_PROFILE_MIN_YEAR, le=TYPICAL_PROFILE_MAX_YEAR)

    @model_validator(mode="after")
    def _range(self) -> "TypicalProfileSource":
        if self.max_kw <= self.min_kw:
            raise ValueError("max_kw must be above min_kw")
        return self


ProfileSource = Annotated[
    HistorianProfileSource | ManualProfileSource | TypicalProfileSource,
    Field(discriminator="kind"),
]


class TypicalPvSource(InputModel):
    """Estimated PV, for a site without PV data: computed for the load's dates from the sun's
    position at latitude/longitude, clear-sky sunlight on a panel at tilt_deg facing azimuth_deg
    (defaults: tilted at the latitude, at most 35 degrees, facing the equator), the system's
    losses and a generic weather mix for `climate` (sizing/typical_pv.py). Rough: no local
    weather, no shading."""

    kind: Literal["typical"] = "typical"
    capacity_kwp: float = Field(gt=0, le=TYPICAL_PV_MAX_KWP)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    climate: TypicalPvClimate = "average"
    tilt_deg: float | None = Field(default=None, ge=0, le=90)
    azimuth_deg: float | None = Field(default=None, ge=0, lt=360)


# The site's PV generation (kW, positive), from historian points, entered samples or a typical
# estimate. With PV, the load is the site's consumption before PV; the run aligns PV onto the
# load's 15-minute slots, so measured PV's dates must cover the load's.
PvSource = Annotated[
    HistorianProfileSource | ManualProfileSource | TypicalPvSource,
    Field(discriminator="kind"),
]


class GridLimits(InputModel):
    """What the grid connection allows. A size meets the limits when import never goes over
    import_limit_kw and at most allowed_pv_curtailment_pct of the PV is wasted at the export
    limit (export above it is curtailed)."""

    import_limit_kw: float | None = Field(default=None, gt=0)
    export_limit_kw: float | None = Field(default=None, ge=0)
    allowed_pv_curtailment_pct: float = Field(default=0, ge=0, le=100)


# --- the assumptions the user enters ---


class BatteryAssumptions(InputModel):
    round_trip_efficiency_pct: float = Field(default=88, gt=50, le=100)
    min_soc_pct: float = Field(default=10, ge=0, lt=100)
    max_soc_pct: float = Field(default=95, gt=0, le=100)
    # Installed costs; without both, a run reports no capex, NPV or payback.
    energy_cost_per_kwh: float | None = Field(default=None, ge=0)
    power_cost_per_kw: float | None = Field(default=None, ge=0)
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
    # IANA zone the billing months are in (and a typical profile's wall time). Empty: the
    # site's (historian) or UTC (manual, typical).
    timezone: str | None = Field(default=None, max_length=64)
    load: ProfileSource | None = None
    pv: PvSource | None = None
    grid: GridLimits | None = None
    # One version of a library tariff (schemas/tariffs.py); without one, no bill or savings.
    tariff: TariffRef | None = None
    battery: BatteryAssumptions | None = None
    finance: FinanceAssumptions | None = None
    candidates: SizeCandidates = Field(default_factory=SizeCandidates)


# --- the data preview: what a run would size against ---


class PreviewDay(BaseModel):
    """An average day: 24 hourly means in the study's time zone (hour 0 = midnight)."""

    label: str  # "Summer (Jun-Aug) weekday"
    days: int  # how many days were averaged
    load_kw: list[float]
    pv_kw: list[float] | None


class PreviewMonth(BaseModel):
    month: str  # YYYY-MM in the study's time zone
    load_kwh: float
    load_peak_kw: float
    pv_kwh: float | None


class PreviewPeakDay(BaseModel):
    """The day of the highest load, 15 minutes at a time."""

    date: str
    times: list[datetime]
    load_kw: list[float]
    pv_kw: list[float] | None


class ProfilePreview(BaseModel):
    """The load (and PV) a run would size against, summarised: totals, monthly energy and
    peaks, average days by season and day type, and the peak day."""

    timezone: str
    start: datetime
    end: datetime
    days: float
    load_kwh: float
    load_peak_kw: float
    load_peak_time: datetime
    load_mean_kw: float
    load_missing_pct: float
    pv_kwh: float | None
    pv_peak_kw: float | None
    months: list[PreviewMonth]
    typical_days: list[PreviewDay]
    peak_day: PreviewPeakDay
    notes: list[str]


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
    import_kwh: float  # the load's energy over the data (consumption, or net import without PV)
    pv_missing_pct: float | None  # share of the load's slots outside the PV data's span
    warnings: list[str]


class SiteOutcome(BaseModel):
    """A year of the site's grid exchange, without a battery or with one size. Energies and hours
    are per year (scaled when the data covers less). Limit fields are None without that limit,
    PV fields None without PV."""

    peak_import_kw: float
    grid_import_kwh: float
    grid_export_kwh: float
    import_over_limit_kwh: float | None
    import_over_limit_hours: float | None
    worst_import_day: str | None  # YYYY-MM-DD with the most energy over the limit
    pv_kwh: float | None
    pv_curtailed_kwh: float | None
    pv_curtailed_pct: float | None
    self_consumption_pct: float | None  # PV used on site (directly or through the battery)
    meets_limits: bool | None  # None: no limit given


class Shortfall(BaseModel):
    """Why a size broke a limit: in every slot over the import limit the battery was either at
    full power or empty; in every slot that curtailed PV it was either charging at full power or
    full. Hours are per year; the worst slot and day are the data's own (UTC time)."""

    hours_power: float  # at full power
    hours_energy: float  # empty (import) / full (export)
    worst_time: datetime  # the slot furthest over (import kW over the limit, or PV curtailed)
    worst_kw: float
    worst_cause: Literal["power", "energy"]
    worst_day: str  # YYYY-MM-DD with the most energy over (or curtailed)
    worst_day_kwh: float


class SizeVerdict(BaseModel):
    """How one size did against the limits, for the results' "why" column. None without limits."""

    meets_limits: bool
    import_shortfall: Shortfall | None  # None: import never over the limit
    curtailment_shortfall: Shortfall | None  # None: no PV curtailed at the export limit
    # How hard the size works to hold the import limit (its margin): the most power it gives for
    # it, and its hardest day with the energy it delivers then; None without an import limit or
    # import over it. deliverable_kwh: its usable energy after discharge losses.
    hold_peak_kw: float | None
    hold_day: str | None
    hold_day_kwh: float | None
    deliverable_kwh: float
    # The same for the export limit: the most power it charges while PV would go over the limit,
    # and its hardest day with the energy it stores then; storable_kwh: its usable energy before
    # charge losses. None without an export limit or PV over it.
    store_peak_kw: float | None
    store_day: str | None
    store_day_kwh: float | None
    storable_kwh: float


class CandidateResult(BaseModel):
    power_kw: float
    energy_kwh: float
    outcome: SiteOutcome
    verdict: SizeVerdict | None
    cycles_per_year: float
    average_peak_reduction_kw: float
    # Money, each None when its inputs are missing: capex needs the battery costs; the bill and
    # savings need a tariff; O&M, NPV and payback need both.
    capex: float | None
    annual_bill_after: float | None  # energy + demand (fixed charges are the same with any size)
    annual_demand_savings: float | None
    annual_energy_cost_change: float | None  # positive = the battery's losses cost more energy
    annual_om_cost: float | None
    first_year_net_savings: float | None
    npv: float | None
    simple_payback_years: float | None  # None: never pays back, or no money inputs


class MonthResult(BaseModel):
    month: str  # YYYY-MM in the study's time zone
    original_peak_kw: float
    shaved_peak_kw: float
    import_over_limit_kwh: float | None
    pv_curtailed_kwh: float | None
    # With a tariff only:
    demand_savings: float | None  # time-of-use and flat demand charges
    energy_cost_before: float | None
    energy_cost_after: float | None
    bill_before: float | None  # the month's whole bill (fixed and minimum charges included)
    bill_after: float | None


class DayProfile(BaseModel):
    """One day of the featured size's dispatch: the worst day for the import limit, else for PV
    curtailment, else the day of the highest import."""

    date: str
    reason: str
    times: list[datetime]
    original_kw: list[float]  # grid exchange without a battery (+ import, - export)
    shaved_kw: list[float]  # with the battery
    battery_kw: list[float]  # + discharge, - charge
    soc_pct: list[float]
    pv_kw: list[float] | None


class SizingNeed(BaseModel):
    """What the limits ask of a battery, from the site's year without one: the largest kW and
    the worst day over each limit, and the size the suggestions are built around (power: the
    larger kW; energy: the worse day through the battery's losses and usable window, at least
    half an hour of the power). None fields: that limit isn't given or never broken."""

    import_over_kw: float | None
    import_over_days: int | None  # days in the data with import over the limit
    import_worst_day: str | None
    import_worst_day_kwh: float | None
    pv_over_kw: float | None  # PV over the export limit (wasted without a battery)
    pv_over_days: int | None
    pv_worst_day: str | None
    pv_worst_day_kwh: float | None
    power_kw: float
    energy_kwh: float


class CandidateBasis(BaseModel):
    """Where the sizes tried came from. limits: need.power_kw x power_factors by need.energy_kwh
    x energy_factors; peak: the peak x peak_fractions, for durations_h hours each; entered:
    every entered power with every entered energy."""

    source: Literal["entered", "limits", "peak"]
    power_factors: list[float]
    energy_factors: list[float]
    peak_fractions: list[float]
    durations_h: list[float]


class SizingTariff(BaseModel):
    """The tariff version a result was billed with."""

    tariff_id: int
    version: int
    name: str
    utility: str
    rate_name: str


class SizingResult(BaseModel):
    ran_at: datetime
    timezone: str
    limits: GridLimits | None
    tariff: SizingTariff | None
    # The yearly energy + demand bill without a battery, and the fixed charges (the same with
    # any battery); None without a tariff.
    annual_bill_before: float | None
    annual_fixed_charges: float | None
    data_quality: DataQuality
    baseline: SiteOutcome  # the site without a battery
    candidates_suggested: bool
    need: SizingNeed | None  # None without limits, or when the site meets them without a battery
    candidate_basis: CandidateBasis
    candidates: list[CandidateResult]
    # The smallest size that meets the limits (by capex when the costs are known, else by kWh
    # then kW); None without limits or when no size meets them.
    recommended_index: int | None
    # How recommended_index was picked: the lowest capex (costs known), else the smallest size
    # (kWh, then kW); None when nothing is recommended.
    recommended_by: Literal["capex", "size"] | None
    best_npv_index: int | None  # None without money results
    # The size the months and the day show: recommended, else best NPV, else the most useful.
    featured_index: int
    featured_months: list[MonthResult]
    featured_day: DayProfile | None
    notes: list[str]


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
