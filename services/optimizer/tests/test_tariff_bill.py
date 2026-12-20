"""The monthly bill of a 15-minute profile under a tariff.

Invariants guarded: a slot's energy price comes from its local hour, weekday/weekend and month
in the billing zone; energy tiers follow the month's import so far; export earns the tier's sell
price, else the tariff's export price; time-of-use demand bills each period's own monthly peak;
flat demand bills the month's peak by the period its month uses, through tiers; a daily fixed
charge bills a full month; the minimum charge tops the bill up; unusual units are noted.
"""

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from optimizer.fake_data.tariffs import ALL_ZERO, WEEKDAY_PEAK, flat_tariff
from optimizer.schemas.tariffs import TariffBody
from optimizer.tariffs.bill import MonthBill, billing_calendar, monthly_bills, tiered_cost

SLOTS_PER_DAY = 96
# 2026-06-01 is a Monday.
JUNE = datetime(2026, 6, 1, tzinfo=UTC)
UTC_ZONE = ZoneInfo("UTC")


def body(**fields: Any) -> TariffBody:
    return TariffBody.model_validate(fields)


def bill_of(load: list[float], tariff: TariffBody, start: datetime = JUNE) -> list[MonthBill]:
    calendar = billing_calendar(start, len(load), UTC_ZONE, tariff)
    return monthly_bills(load, calendar, tariff)


def tou_energy() -> TariffBody:
    return body(
        energy={
            "periods": [[{"rate": 0.10}], [{"rate": 0.30}]],
            "schedule": {"weekday": WEEKDAY_PEAK, "weekend": ALL_ZERO},
        }
    )


class TestEnergy:
    def test_peak_hours_cost_more_on_weekdays_only(self) -> None:
        load = [4.0] * SLOTS_PER_DAY  # 1 kWh per slot, 24 kWh a day
        monday = bill_of(load, tou_energy())[0]
        # 5 peak hours (20 slots) at 0.30, 19 hours (76 slots) at 0.10.
        assert monday.energy_cost == pytest.approx(20 * 0.30 + 76 * 0.10)
        saturday = bill_of(load, tou_energy(), datetime(2026, 6, 6, tzinfo=UTC))[0]
        assert saturday.energy_cost == pytest.approx(96 * 0.10)

    def test_hours_are_local_to_the_billing_zone(self) -> None:
        tariff = tou_energy()
        load = [4.0] * SLOTS_PER_DAY
        # 16:00-21:00 in Los Angeles (UTC-7 in June) is 23:00-04:00 UTC.
        calendar = billing_calendar(JUNE, len(load), ZoneInfo("America/Los_Angeles"), tariff)
        assert calendar.energy_period is not None
        assert calendar.energy_period[23 * 4] == 1 and calendar.energy_period[16 * 4] == 0

    def test_tiers_follow_the_months_import(self) -> None:
        tariff = body(
            energy={
                "periods": [[{"rate": 0.10, "max_units": 10, "unit": "kWh"}, {"rate": 0.20}]],
                "schedule": {"weekday": ALL_ZERO, "weekend": ALL_ZERO},
            }
        )
        load = [4.0] * 20  # 20 kWh
        assert bill_of(load, tariff)[0].energy_cost == pytest.approx(10 * 0.10 + 10 * 0.20)

    def test_export_earns_sell_else_the_export_price(self) -> None:
        load = [-4.0] * 4  # 4 kWh exported
        assert bill_of(load, flat_tariff(0, 0.2, export_per_kwh=0.05))[0].energy_cost == (
            pytest.approx(-4 * 0.05)
        )
        with_sell = body(
            energy={
                "periods": [[{"rate": 0.2, "sell": 0.08}]],
                "schedule": {"weekday": ALL_ZERO, "weekend": ALL_ZERO},
            },
            export_price_per_kwh=0.05,
        )
        assert bill_of(load, with_sell)[0].energy_cost == pytest.approx(-4 * 0.08)

    def test_fuel_adjustment_of_the_month(self) -> None:
        tariff = body(
            energy={
                "periods": [[{"rate": 0.10}]],
                "schedule": {"weekday": ALL_ZERO, "weekend": ALL_ZERO},
                "fuel_adjustments_monthly": [0.0] * 5 + [0.02] + [0.0] * 6,
            }
        )
        assert bill_of([4.0] * 4, tariff)[0].energy_cost == pytest.approx(4 * 0.12)


class TestDemand:
    def test_time_of_use_demand_bills_each_periods_peak(self) -> None:
        tariff = body(
            demand={
                "periods": [[{"rate": 2.0}], [{"rate": 10.0}]],
                "schedule": {"weekday": WEEKDAY_PEAK, "weekend": ALL_ZERO},
            }
        )
        load = [100.0] * SLOTS_PER_DAY
        load[8 * 4] = 500.0  # off-peak spike at 08:00
        load[17 * 4] = 300.0  # peak-period high at 17:00
        bill = bill_of(load, tariff)[0]
        assert bill.period_peaks_kw == {0: 500.0, 1: 300.0}
        assert bill.demand_cost == pytest.approx(500 * 2.0 + 300 * 10.0)

    def test_flat_demand_uses_the_months_period_and_tiers(self) -> None:
        tariff = body(
            flat_demand={
                "periods": [[{"rate": 5.0}], [{"rate": 10.0, "max_units": 100}, {"rate": 20.0}]],
                "months": [0] * 5 + [1] + [0] * 6,  # June: period 1
            }
        )
        assert bill_of([150.0] * 4, tariff)[0].flat_demand_cost == pytest.approx(100 * 10 + 50 * 20)

    def test_tiered_cost_past_the_last_limit(self) -> None:
        tiers = body(
            flat_demand={"periods": [[{"rate": 1.0, "max_units": 10}]], "months": [0] * 12}
        ).flat_demand
        assert tiers is not None
        assert tiered_cost(15, tiers.periods[0]) == pytest.approx(15)


class TestFixedAndMinimum:
    def test_daily_fixed_charge_bills_a_full_month(self) -> None:
        tariff = body(fixed_charge={"amount": 2.0, "per": "day"})
        assert bill_of([0.0] * 4, tariff)[0].fixed_cost == pytest.approx(30 * 2.0)

    def test_minimum_charge_tops_up(self) -> None:
        tariff = flat_tariff(0, 0.1).model_copy(
            update={
                "minimum_charge": body(fixed_charge={"amount": 50, "per": "month"}).fixed_charge
            }
        )
        bill = bill_of([4.0] * 4, tariff)[0]
        assert bill.total == pytest.approx(50)


class TestNotes:
    def test_unusual_units_and_left_out_charges_are_noted(self) -> None:
        tariff = body(
            demand={
                "periods": [[{"rate": 1.0}]],
                "schedule": {"weekday": ALL_ZERO, "weekend": ALL_ZERO},
                "unit": "kVA",
                "window_minutes": 30,
            },
            net_metering="Net Metering",
            unsupported=["demandratchetpercentage"],
        )
        notes = " ".join(billing_calendar(JUNE, 4, UTC_ZONE, tariff).notes)
        assert "kVA" in notes and "30 minutes" in notes
        assert "Net Metering" in notes and "demandratchetpercentage" in notes


class TestValidation:
    def test_a_schedule_naming_a_missing_period_is_refused(self) -> None:
        with pytest.raises(ValueError, match="names a period"):
            body(
                energy={
                    "periods": [[{"rate": 0.1}]],
                    "schedule": {"weekday": WEEKDAY_PEAK, "weekend": ALL_ZERO},
                }
            )
