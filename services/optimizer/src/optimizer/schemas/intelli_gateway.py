"""intelli-gateway's `UtilityRate` (contracts/openapi/intelli-gateway.openapi.json), as far as this
service reads it: the page fetches a rate from the gateway and posts it here unchanged, so a
tariff import takes the gateway's shape. Partial and lenient (unknown fields ignored);
`tests/test_intelli_gateway_contract.py` checks every field against the published contract."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GatewayModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


class GatewayRateTier(GatewayModel):
    rate: float
    adjustment: float = 0.0
    max_units: float | None = None
    unit: str | None = None
    sell: float | None = None


class GatewayTouSchedule(GatewayModel):
    weekday: list[list[int]]
    weekend: list[list[int]]


class GatewayEnergyCharges(GatewayModel):
    periods: list[list[GatewayRateTier]]
    schedule: GatewayTouSchedule
    fuel_adjustments_monthly: list[float] | None = None


class GatewayDemandCharges(GatewayModel):
    periods: list[list[GatewayRateTier]]
    schedule: GatewayTouSchedule
    unit: str | None = None
    window_minutes: float | None = None


class GatewayFlatDemandCharges(GatewayModel):
    periods: list[list[GatewayRateTier]]
    months: list[int]
    unit: str | None = None


class GatewayFixedCharge(GatewayModel):
    amount: float
    per: str


class GatewayUtilityRate(GatewayModel):
    label: str = Field(max_length=64)
    utility: str
    name: str
    sector: str | None = None
    uri: str | None = None
    source_url: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    supersedes: str | None = None
    revised_at: datetime | None = None
    fetched_at: datetime
    energy: GatewayEnergyCharges | None = None
    demand: GatewayDemandCharges | None = None
    flat_demand: GatewayFlatDemandCharges | None = None
    fixed_charge: GatewayFixedCharge | None = None
    minimum_charge: GatewayFixedCharge | None = None
    net_metering: str | None = None
    comments: list[str] = Field(default_factory=list[str])
    unsupported: list[str] = Field(default_factory=list[str])
