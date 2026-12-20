"""Expanding a library tariff onto the slots: TOU prices by local time, first tiers, fuel
adjustments, sell prices, and demand periods per billing month."""

from datetime import UTC, datetime

import pytest
from scheduling_helpers import every_hour, flat_demand, hours_of_day, site_tariff

from optimizer.scheduling.tariff import FLAT_DEMAND_CHARGE, expand_tariff, tou_demand_charge
from optimizer.schemas.scheduling import SiteTariff
from optimizer.schemas.tariffs import (
    DemandCharges,
    EnergyCharges,
    RateTier,
    TariffBody,
    TouSchedule,
)
from optimizer.utils.exceptions import SchedulingInputError

# On-peak 16:00-21:00 local on weekdays only.
WEEKDAY_PEAK = TouSchedule(weekday=hours_of_day(16, 21), weekend=every_hour())


def tou_body() -> TariffBody:
    return TariffBody(
        energy=EnergyCharges(
            periods=[
                [RateTier(rate=0.2, sell=0.05)],
                # Tiered: the dispatch sees the first tier.
                [RateTier(rate=0.45, adjustment=0.05, max_units=1000), RateTier(rate=0.9)],
            ],
            schedule=WEEKDAY_PEAK,
        ),
        demand=DemandCharges(
            periods=[[RateTier(rate=0.0)], [RateTier(rate=20.0)]], schedule=WEEKDAY_PEAK
        ),
        flat_demand=flat_demand(10.0),
        export_price_per_kwh=0.01,
    )


LOS_ANGELES = site_tariff(tou_body(), "America/Los_Angeles")


def test_prices_follow_local_time_at_the_first_tier() -> None:
    # Wed 2026-06-03 16:00 in Los Angeles (PDT, UTC-7) is 23:00 UTC.
    slots = expand_tariff(LOS_ANGELES, datetime(2026, 6, 3, 22, 45, tzinfo=UTC), 2)
    assert slots.import_price_per_kwh == (0.2, 0.5)
    # Off-peak's tier sells at 0.05; on-peak's has no sell price, so the tariff's export price.
    assert slots.export_price_per_kwh == (0.05, 0.01)


def test_weekend_is_off_peak_and_a_free_demand_period_is_left_out() -> None:
    # Sat 2026-06-06 17:00 PDT.
    slots = expand_tariff(LOS_ANGELES, datetime(2026, 6, 7, 0, tzinfo=UTC), 1)
    assert slots.import_price_per_kwh == (0.2,)
    assert [period.charge_name for period in slots.demand_periods] == [FLAT_DEMAND_CHARGE]


def test_tou_and_flat_demand_periods() -> None:
    slots = expand_tariff(LOS_ANGELES, datetime(2026, 6, 3, 22, 45, tzinfo=UTC), 2)
    periods = {period.key: period for period in slots.demand_periods}
    assert periods[(FLAT_DEMAND_CHARGE, "2026-06")].slot_indices == (0, 1)
    on_peak = periods[(tou_demand_charge(1), "2026-06")]
    assert on_peak.slot_indices == (1,)
    assert on_peak.rate_per_kw_month == 20.0


def test_demand_periods_split_at_the_billing_month() -> None:
    # 2026-06-30 23:00 PDT -> two hours: one in June, one in July (local).
    slots = expand_tariff(LOS_ANGELES, datetime(2026, 7, 1, 6, tzinfo=UTC), 8)
    keys = {period.key: period.slot_indices for period in slots.demand_periods}
    assert keys == {
        (FLAT_DEMAND_CHARGE, "2026-06"): (0, 1, 2, 3),
        (FLAT_DEMAND_CHARGE, "2026-07"): (4, 5, 6, 7),
    }


def test_fuel_adjustment_and_no_energy_charges() -> None:
    fuel = [0.0] * 12
    fuel[5] = 0.03  # June
    body = TariffBody(
        energy=EnergyCharges(
            periods=[[RateTier(rate=0.1)]],
            schedule=TouSchedule(weekday=every_hour(), weekend=every_hour()),
            fuel_adjustments_monthly=fuel,
        )
    )
    june = datetime(2026, 6, 10, tzinfo=UTC)
    assert expand_tariff(site_tariff(body), june, 1).import_price_per_kwh == (pytest.approx(0.13),)
    demand_only = site_tariff(TariffBody(flat_demand=flat_demand(5.0), export_price_per_kwh=0.02))
    slots = expand_tariff(demand_only, june, 1)
    assert (slots.import_price_per_kwh, slots.export_price_per_kwh) == ((0.0,), (0.02,))


def test_bad_inputs_are_refused() -> None:
    with pytest.raises(SchedulingInputError, match="time zone"):
        SiteTariff(body=TariffBody(), timezone="Mars/Olympus")
    with pytest.raises(SchedulingInputError, match="UTC offset"):
        expand_tariff(LOS_ANGELES, datetime(2026, 6, 1), 1)
