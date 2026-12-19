"""Peak-shaving dispatch: the battery holds the lowest target its power and energy allow."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from optimizer.constants.sizing import SIZING_SLOT_HOURS
from optimizer.sizing.peak_shaving import BatterySpec, dispatch, lowest_target, month_slices

SLOTS_PER_HOUR = 4


def lossless(power_kw: float, energy_kwh: float) -> BatterySpec:
    return BatterySpec(
        power_kw=power_kw,
        energy_kwh=energy_kwh,
        min_soc_fraction=0.0,
        max_soc_fraction=1.0,
        round_trip_efficiency=1.0,
    )


def spike_day(spike_kw: float, spike_hours: int, base_kw: float = 100.0) -> list[float]:
    """A day at base_kw with a spike from noon."""
    load = [base_kw] * 24 * SLOTS_PER_HOUR
    for index in range(12 * SLOTS_PER_HOUR, (12 + spike_hours) * SLOTS_PER_HOUR):
        load[index] = spike_kw
    return load


class TestLowestTarget:
    def test_just_enough_energy_shaves_the_whole_spike(self) -> None:
        # 100 kW above the base for 2 h = 200 kWh: exactly down to the base.
        spec = lossless(power_kw=150, energy_kwh=200)
        target = lowest_target(spike_day(200, 2), spec.max_kwh, spec)
        assert target == pytest.approx(100, abs=0.01)

    def test_more_energy_also_shaves_the_base(self) -> None:
        # 500 kWh over one day: (100 - T) * 22 h + (200 - T) * 2 h = 500 -> T = 87.5
        spec = lossless(power_kw=150, energy_kwh=500)
        target = lowest_target(spike_day(200, 2), spec.max_kwh, spec)
        assert target == pytest.approx(87.5, abs=0.01)

    def test_power_limits_the_target(self) -> None:
        spec = lossless(power_kw=50, energy_kwh=500)
        assert lowest_target(spike_day(200, 2), spec.max_kwh, spec) == pytest.approx(150)

    def test_energy_limits_the_target(self) -> None:
        # (200 - T) kW for 2 h <= 100 kWh -> T = 150
        spec = lossless(power_kw=100, energy_kwh=100)
        target = lowest_target(spike_day(200, 2), spec.max_kwh, spec)
        assert target == pytest.approx(150, abs=0.01)

    def test_losses_raise_the_target(self) -> None:
        lossy = BatterySpec(100, 100, 0.0, 1.0, round_trip_efficiency=0.81)  # 90% each way
        target = lowest_target(spike_day(200, 2), lossy.max_kwh, lossy)
        # (200 - T) * 2 h <= 100 kWh * 0.9 -> T = 155
        assert target == pytest.approx(155, abs=0.01)

    def test_a_profile_that_never_imports_is_left_alone(self) -> None:
        spec = lossless(100, 100)
        assert lowest_target([-10.0, -5.0], spec.max_kwh, spec) == -5.0


class TestDispatch:
    def test_grid_stays_at_the_target_and_soc_in_its_window(self) -> None:
        spec = BatterySpec(80, 200, 0.1, 0.9, 0.88)
        load = spike_day(220, 3) * 3
        months = month_slices(datetime(2026, 3, 1, tzinfo=UTC), len(load), ZoneInfo("UTC"))
        result = dispatch(load, months, spec)
        target = result.month_targets_kw[0]
        assert max(result.grid_kw) <= target + 1e-6
        assert all(spec.min_kwh - 1e-9 <= soc <= spec.max_kwh + 1e-9 for soc in result.soc_kwh)
        assert all(abs(power) <= spec.power_kw + 1e-9 for power in result.battery_kw)

    def test_energy_balance(self) -> None:
        spec = BatterySpec(80, 200, 0.1, 0.9, 0.81)
        load = spike_day(220, 3) * 2
        months = month_slices(datetime(2026, 3, 1, tzinfo=UTC), len(load), ZoneInfo("UTC"))
        result = dispatch(load, months, spec)
        charged = -sum(p for p in result.battery_kw if p < 0) * SIZING_SLOT_HOURS
        discharged = sum(p for p in result.battery_kw if p > 0) * SIZING_SLOT_HOURS
        stored_change = result.soc_kwh[-1] - spec.max_kwh
        assert charged * 0.9 - discharged / 0.9 == pytest.approx(stored_change)


class TestMonthSlices:
    def test_months_split_in_the_billing_zone(self) -> None:
        # 2026-01-31 23:00 UTC = 2026-01-31 15:00 in Los Angeles; 2026-02-01 08:00 UTC = 00:00 LA.
        start = datetime(2026, 1, 31, 23, 0, tzinfo=UTC)
        slots = 12 * SLOTS_PER_HOUR
        months = month_slices(start, slots, ZoneInfo("America/Los_Angeles"))
        assert [month.label for month in months] == ["2026-01", "2026-02"]
        assert months[0].end == 9 * SLOTS_PER_HOUR
        assert months[0].days_in_month == 31
        assert months[1].days_in_month == 28
