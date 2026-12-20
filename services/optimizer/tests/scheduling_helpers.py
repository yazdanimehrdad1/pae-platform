"""Small scheduling problems with answers that can be worked out by hand (1 h = 4 slots)."""

from collections.abc import Sequence
from datetime import UTC, datetime

from optimizer.scheduling.receding_horizon import full_period_problem
from optimizer.schemas.scheduling import BatteryUnit, ScheduleProblem, SiteLimits, SiteTariff
from optimizer.schemas.tariffs import (
    EnergyCharges,
    FlatDemandCharges,
    RateTier,
    TariffBody,
    TouSchedule,
)

START = datetime(2026, 6, 1, tzinfo=UTC)
SLOTS_PER_HOUR = 4


def battery(
    power_kw: float = 100.0,
    energy_kwh: float = 100.0,
    efficiency: float = 1.0,
    asset_id: str = "bess1",
) -> BatteryUnit:
    return BatteryUnit(
        asset_id=asset_id,
        power_kw=power_kw,
        energy_kwh=energy_kwh,
        min_soc_fraction=0.0,
        max_soc_fraction=1.0,
        charge_efficiency=efficiency,
        discharge_efficiency=efficiency,
    )


def every_hour(period: int = 0) -> list[list[int]]:
    return [[period] * 24 for _ in range(12)]


def hours_of_day(first_hour: int, end_hour: int, inside: int = 1) -> list[list[int]]:
    """12 x 24 periods: `inside` for local hours [first_hour, end_hour), else 0."""
    return [
        [inside if first_hour <= hour < end_hour else 0 for hour in range(24)] for _ in range(12)
    ]


def site_tariff(
    body: TariffBody,
    timezone: str = "UTC",
) -> SiteTariff:
    return SiteTariff(body=body, timezone=timezone)


def flat_demand(rate: float) -> FlatDemandCharges:
    return FlatDemandCharges(periods=[[RateTier(rate=rate)]], months=[0] * 12)


def flat_tariff(
    import_price: float = 0.1,
    export_price: float = 0.0,
    demand_rate: float | None = None,
) -> SiteTariff:
    return site_tariff(
        TariffBody(
            energy=EnergyCharges(
                periods=[[RateTier(rate=import_price)]],
                schedule=TouSchedule(weekday=every_hour(), weekend=every_hour()),
            ),
            export_price_per_kwh=export_price,
            flat_demand=None if demand_rate is None else flat_demand(demand_rate),
        )
    )


def tou_tariff(
    off_peak: float,
    on_peak: float,
    first_hour: int,
    end_hour: int,
    demand_rate: float | None = None,
) -> SiteTariff:
    """`on_peak` $/kWh in local hours [first_hour, end_hour) every day, else `off_peak`."""
    peak_hours = hours_of_day(first_hour, end_hour)
    return site_tariff(
        TariffBody(
            energy=EnergyCharges(
                periods=[[RateTier(rate=off_peak)], [RateTier(rate=on_peak)]],
                schedule=TouSchedule(weekday=peak_hours, weekend=peak_hours),
            ),
            flat_demand=None if demand_rate is None else flat_demand(demand_rate),
        )
    )


def with_export(tariff: SiteTariff, export_price: float) -> SiteTariff:
    body = tariff.body.model_copy(update={"export_price_per_kwh": export_price})
    return SiteTariff(body=body, timezone=tariff.timezone)


def hours(value: float, hour_count: int) -> list[float]:
    return [value] * hour_count * SLOTS_PER_HOUR


def problem(
    load_kw: Sequence[float],
    pv_kw: Sequence[float] | None = None,
    batteries: Sequence[BatteryUnit] = (),
    soc_kwh: Sequence[float] = (),
    tariff: SiteTariff | None = None,
    limits: SiteLimits | None = None,
    degradation_cost_per_kwh: float = 0.0,
    terminal_energy_value_per_kwh: float = 0.0,
) -> ScheduleProblem:
    return full_period_problem(
        START,
        load_kw,
        [0.0] * len(load_kw) if pv_kw is None else pv_kw,
        batteries,
        soc_kwh,
        flat_tariff() if tariff is None else tariff,
        SiteLimits() if limits is None else limits,
        degradation_cost_per_kwh,
        terminal_energy_value_per_kwh,
    )
