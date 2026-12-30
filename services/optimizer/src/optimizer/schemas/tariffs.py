"""Tariffs: the library of electricity rates sizing (and later the EMS scheduler) bills against.

A tariff has versions; each version's body is immutable, so a study that pins a version always
gets the same bill. A body follows the shape of OpenEI's Utility Rate Database (URDB), which
both kinds of tariff use:
- **imported** (`source: urdb`): a copy of a URDB rate the page fetched from intelli-gateway;
  "refresh" stores a newer copy as a new version
- **manual**: entered by a user (a flat rate is one period with an all-zero schedule)

A charge has **periods**, each a list of **tiers** (a tier's price applies up to its
`max_units`, then the next tier's); a **schedule** says which period applies when: 12 months x
24 hours of the local day, one matrix for weekdays, one for weekends. Prices are
`rate + adjustment`, in $ per the charge's unit.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from optimizer.constants.tariffs import (
    TARIFF_MAX_PERIODS,
    TARIFF_MAX_TIERS,
    TARIFF_NAME_MAX_LENGTH,
    TARIFF_SCHEDULE_HOURS,
    TARIFF_SCHEDULE_MONTHS,
)

TariffSource = Literal["urdb", "manual"]
ChargeInterval = Literal["day", "month", "year"]


class TariffModel(BaseModel):
    """Tariff bodies refuse unknown fields, so a typo isn't silently ignored."""

    model_config = ConfigDict(extra="forbid")


class RateTier(TariffModel):
    rate: float = Field(description="Price per unit before adjustments, $")
    adjustment: float = Field(default=0.0, description="Added to `rate`, $ per unit")
    max_units: float | None = Field(
        default=None, gt=0, description="This tier applies up to this many units; None: no limit"
    )
    unit: str | None = Field(default=None, max_length=32, description="e.g. kWh, kW")
    sell: float | None = Field(
        default=None, description="Energy only: price paid for exported kWh, $"
    )

    @property
    def price(self) -> float:
        return self.rate + self.adjustment


Periods = list[list[RateTier]]


def _check_periods(periods: Periods) -> None:
    if not 1 <= len(periods) <= TARIFF_MAX_PERIODS:
        raise ValueError(f"1 to {TARIFF_MAX_PERIODS} periods")
    if any(not 1 <= len(tiers) <= TARIFF_MAX_TIERS for tiers in periods):
        raise ValueError(f"every period needs 1 to {TARIFF_MAX_TIERS} tiers")


def _check_matrix(name: str, matrix: list[list[int]], period_count: int) -> None:
    if len(matrix) != TARIFF_SCHEDULE_MONTHS or any(
        len(month) != TARIFF_SCHEDULE_HOURS for month in matrix
    ):
        raise ValueError(f"the {name} schedule must be 12 months x 24 hours")
    if any(not 0 <= index < period_count for month in matrix for index in month):
        raise ValueError(f"the {name} schedule names a period the charge doesn't have")


class TouSchedule(TariffModel):
    weekday: list[list[int]] = Field(description="12 months x 24 hours of period indices")
    weekend: list[list[int]] = Field(description="12 months x 24 hours of period indices")


class EnergyCharges(TariffModel):
    periods: Periods = Field(description="Per period, its tiers ($/kWh; tiers by kWh a month)")
    schedule: TouSchedule
    fuel_adjustments_monthly: list[float] | None = Field(
        default=None, min_length=12, max_length=12, description="$/kWh added in each month"
    )

    @model_validator(mode="after")
    def _consistent(self) -> "EnergyCharges":
        _check_periods(self.periods)
        _check_matrix("weekday", self.schedule.weekday, len(self.periods))
        _check_matrix("weekend", self.schedule.weekend, len(self.periods))
        return self


class DemandCharges(TariffModel):
    """Time-of-use demand: per period, the month's highest 15-minute demand in its hours."""

    periods: Periods = Field(description="Per period, its tiers ($/kW; tiers by kW)")
    schedule: TouSchedule
    unit: str | None = Field(default=None, max_length=32, description="kW, kVA, hp, ...")
    window_minutes: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _consistent(self) -> "DemandCharges":
        _check_periods(self.periods)
        _check_matrix("weekday", self.schedule.weekday, len(self.periods))
        _check_matrix("weekend", self.schedule.weekend, len(self.periods))
        return self


class FlatDemandCharges(TariffModel):
    """The month's highest 15-minute demand at any hour, priced by the period its month uses."""

    periods: Periods = Field(description="Per period, its tiers ($/kW)")
    months: list[int] = Field(min_length=12, max_length=12, description="Period of each month")
    unit: str | None = Field(default=None, max_length=32)

    @model_validator(mode="after")
    def _consistent(self) -> "FlatDemandCharges":
        _check_periods(self.periods)
        if any(not 0 <= index < len(self.periods) for index in self.months):
            raise ValueError("a month names a period the flat demand charge doesn't have")
        return self


class FixedCharge(TariffModel):
    amount: float = Field(ge=0, description="$ per interval")
    per: ChargeInterval


class UrdbOrigin(TariffModel):
    """Where an imported version came from."""

    label: str = Field(max_length=64, description="The rate's id in URDB")
    uri: str | None = Field(default=None, max_length=500)
    source_url: str | None = Field(default=None, max_length=500)
    start_date: datetime | None = None
    end_date: datetime | None = None
    supersedes: str | None = Field(default=None, max_length=64)
    revised_at: datetime | None = Field(default=None, description="Its latest edit in URDB")
    fetched_at: datetime


class TariffBody(TariffModel):
    utility: str = Field(default="", max_length=TARIFF_NAME_MAX_LENGTH)
    rate_name: str = Field(default="", max_length=TARIFF_NAME_MAX_LENGTH)
    sector: str | None = Field(default=None, max_length=32)
    energy: EnergyCharges | None = None
    demand: DemandCharges | None = None
    flat_demand: FlatDemandCharges | None = None
    fixed_charge: FixedCharge | None = None
    minimum_charge: FixedCharge | None = None
    export_price_per_kwh: float = Field(
        default=0.0, ge=0, description="Paid for exported kWh when the energy tier has no `sell`"
    )
    net_metering: str | None = Field(default=None, max_length=64)
    comments: list[str] = Field(default_factory=list[str], max_length=20)
    unsupported: list[str] = Field(
        default_factory=list[str],
        max_length=50,
        description="Charges of the source rate this body leaves out (URDB field names)",
    )
    urdb: UrdbOrigin | None = None


class TariffVersionInfo(BaseModel):
    version: int
    created_at: datetime
    note: str


class TariffSummary(BaseModel):
    id: int
    name: str
    source: TariffSource
    utility: str
    rate_name: str
    urdb_label: str | None
    current_version: int
    created_at: datetime
    updated_at: datetime


class Tariff(TariffSummary):
    body: TariffBody = Field(description="The current version's body")
    versions: list[TariffVersionInfo] = Field(description="Newest first")


class TariffVersion(BaseModel):
    tariff_id: int
    name: str
    version: int
    created_at: datetime
    note: str
    body: TariffBody


class TariffRef(TariffModel):
    """A study's tariff: one version of a library tariff."""

    tariff_id: int
    version: int = Field(ge=1)
