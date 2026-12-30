"""Utility rates (electricity tariffs), normalized from the rate database (URDB now). These are
also the API's response bodies: the BESS sizing page reads them here and hands the chosen rate to
the optimizer, which keeps its own copy.

The shape follows URDB's, which most tariff tools share:
- a charge has **periods**, each a list of **tiers** (the first tier's price applies up to its
  `max` units, then the next; a single tier is a flat price for the period)
- a **schedule** says which period applies when: 12 months x 24 hours (0 = 0:00-1:00 local
  time), one matrix for weekdays and one for weekends, each value a period index (0-based)
- prices are `rate + adjustment`, in $ per the charge's unit
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

UtilitySector = Literal["Commercial", "Industrial", "Residential", "Lighting"]
ChargeInterval = Literal["day", "month", "year"]


class RateTier(BaseModel):
    rate: float = Field(description="Price per unit before adjustments, $")
    adjustment: float = Field(default=0.0, description="Added to `rate` (riders, fuel), $")
    max_units: float | None = Field(
        default=None, description="This tier applies up to this many units; None: no limit"
    )
    unit: str | None = Field(default=None, description="As URDB gives it, e.g. kWh, kW")
    sell: float | None = Field(default=None, description="Price paid for export, $ per unit")


class TouSchedule(BaseModel):
    weekday: list[list[int]] = Field(description="12 months x 24 hours of period indices")
    weekend: list[list[int]] = Field(description="12 months x 24 hours of period indices")


class EnergyCharges(BaseModel):
    periods: list[list[RateTier]] = Field(description="Per period, its tiers ($/kWh)")
    schedule: TouSchedule
    fuel_adjustments_monthly: list[float] | None = Field(
        default=None, description="12 values, $/kWh added in each month"
    )


class DemandCharges(BaseModel):
    """Time-of-use demand charges: per period, the month's highest demand in its hours."""

    periods: list[list[RateTier]]
    schedule: TouSchedule
    unit: str | None = Field(default=None, description="kW, kVA, hp (daily variants exist)")
    window_minutes: float | None = Field(
        default=None, description="The interval demand is averaged over (often 15)"
    )


class FlatDemandCharges(BaseModel):
    """The month's highest demand at any time, priced by the period its month uses."""

    periods: list[list[RateTier]]
    months: list[int] = Field(description="12 period indices, January first")
    unit: str | None = None


class FixedCharge(BaseModel):
    amount: float = Field(description="$ per interval")
    per: ChargeInterval


class UtilityRateSummary(BaseModel):
    label: str = Field(description="The rate's id in the rate database")
    utility: str
    utility_eia_id: int | None = Field(default=None, description="The utility's EIA id")
    name: str
    sector: str | None = None
    service_type: str | None = None
    description: str | None = None
    start_date: datetime | None = Field(default=None, description="When it took effect")
    end_date: datetime | None = Field(default=None, description="When it ended, if it has")
    is_default: bool | None = Field(
        default=None, description="The utility's most common rate for its sector"
    )
    approved: bool | None = Field(default=None, description="Verified by a URDB reviewer")
    peak_kw_min: float | None = Field(default=None, description="Eligibility: lowest demand, kW")
    peak_kw_max: float | None = Field(default=None, description="Eligibility: highest demand, kW")
    voltage_category: str | None = None
    uri: str | None = Field(default=None, description="The rate's page on OpenEI")


class UtilityRate(UtilityRateSummary):
    supersedes: str | None = Field(default=None, description="Label of the rate this replaced")
    source_url: str | None = Field(default=None, description="The utility's tariff document")
    revised_at: datetime | None = Field(
        default=None, description="The rate's latest edit in the rate database"
    )
    fetched_at: datetime
    energy: EnergyCharges | None = None
    demand: DemandCharges | None = None
    flat_demand: FlatDemandCharges | None = None
    fixed_charge: FixedCharge | None = None
    minimum_charge: FixedCharge | None = None
    net_metering: str | None = Field(
        default=None, description="URDB's dgrules: Net Metering, Net Billing ..., Buy All Sell All"
    )
    comments: list[str] = Field(default_factory=list[str], description="The reviewers' notes")
    unsupported: list[str] = Field(
        default_factory=list[str],
        description="Charges the rate has that this model leaves out (URDB field names)",
    )
    problems: list[str] = Field(
        default_factory=list[str],
        description="Parts of the rate that were malformed and dropped",
    )


class UtilityRateSearch(BaseModel):
    items: list[UtilityRateSummary]
    truncated: bool = Field(description="More rates matched than one page holds: narrow it")


class UtilityRateStatus(BaseModel):
    """Whether a saved copy of a rate is still current."""

    label: str
    checked_at: datetime
    found: bool = Field(description="False: the rate is no longer in the rate database")
    ended: bool = Field(description="Its end date has passed")
    end_date: datetime | None = None
    revised_at: datetime | None = Field(
        default=None, description="Its latest edit (compare with the copy's)"
    )
    superseded_by: list[UtilityRateSummary] = Field(
        default_factory=list[UtilityRateSummary],
        description="Rates in effect now that name this one as the rate they replace",
    )
