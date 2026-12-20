"""Dispatch: the battery holds the month's import target (the lowest its power and energy allow,
or the import limit), stores PV, leaves room for PV over the export limit, and curtails the rest."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from optimizer.constants.sizing import SIZING_SLOT_HOURS
from optimizer.fake_data.tariffs import flat_tariff
from optimizer.schemas.sizing import GridLimits, SizeVerdict
from optimizer.sizing.dispatch import (
    BatterySpec,
    DispatchRule,
    dispatch,
    lowest_target,
    pv_room_kwh,
    without_battery,
)
from optimizer.sizing.outcome import site_outcome, size_verdict
from optimizer.tariffs.bill import BillingMonth, billing_calendar

SLOTS_PER_HOUR = 4
SHAVE = DispatchRule(None, None, shave_peaks=True, self_consumption=False)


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


def billing_months(start: datetime, slots: int, zone: ZoneInfo) -> list[BillingMonth]:
    return billing_calendar(start, slots, zone, flat_tariff(10, 0.1)).months


class TestDispatch:
    def test_grid_stays_at_the_target_and_soc_in_its_window(self) -> None:
        spec = BatterySpec(80, 200, 0.1, 0.9, 0.88)
        load = spike_day(220, 3) * 3
        months = billing_months(datetime(2026, 3, 1, tzinfo=UTC), len(load), ZoneInfo("UTC"))
        result = dispatch(load, months, spec, SHAVE)
        target = result.month_targets_kw[0]
        assert max(result.grid_kw) <= target + 1e-6
        assert all(spec.min_kwh - 1e-9 <= soc <= spec.max_kwh + 1e-9 for soc in result.soc_kwh)
        assert all(abs(power) <= spec.power_kw + 1e-9 for power in result.battery_kw)

    def test_energy_balance(self) -> None:
        spec = BatterySpec(80, 200, 0.1, 0.9, 0.81)
        load = spike_day(220, 3) * 2
        months = billing_months(datetime(2026, 3, 1, tzinfo=UTC), len(load), ZoneInfo("UTC"))
        result = dispatch(load, months, spec, SHAVE)
        charged = -sum(p for p in result.battery_kw if p < 0) * SIZING_SLOT_HOURS
        discharged = sum(p for p in result.battery_kw if p > 0) * SIZING_SLOT_HOURS
        stored_change = result.soc_kwh[-1] - spec.max_kwh
        assert charged * 0.9 - discharged / 0.9 == pytest.approx(stored_change)


class TestBillingMonths:
    def test_months_split_in_the_billing_zone(self) -> None:
        # 2026-01-31 23:00 UTC = 2026-01-31 15:00 in Los Angeles; 2026-02-01 08:00 UTC = 00:00 LA.
        start = datetime(2026, 1, 31, 23, 0, tzinfo=UTC)
        slots = 12 * SLOTS_PER_HOUR
        months = billing_months(start, slots, ZoneInfo("America/Los_Angeles"))
        assert [month.label for month in months] == ["2026-01", "2026-02"]
        assert months[0].end == 9 * SLOTS_PER_HOUR
        assert months[0].days_in_month == 31
        assert months[1].days_in_month == 28


def utc_months(slots: int) -> list[BillingMonth]:
    return billing_months(datetime(2026, 3, 1, tzinfo=UTC), slots, ZoneInfo("UTC"))


def solar_day(peak_pv_kw: float, load_kw: float = 100.0) -> list[float]:
    """Net load of a day: load_kw, minus PV rising to peak_pv_kw at noon (6:00-18:00)."""
    net: list[float] = []
    for slot in range(24 * SLOTS_PER_HOUR):
        hour = slot / SLOTS_PER_HOUR
        pv = max(0.0, peak_pv_kw * (1 - abs(hour - 12) / 6)) if 6 <= hour <= 18 else 0.0
        net.append(load_kw - pv)
    return net


class TestImportLimit:
    def test_the_limit_is_the_target_and_holds_when_the_battery_is_big_enough(self) -> None:
        rule = DispatchRule(150.0, None, shave_peaks=False, self_consumption=False)
        load = spike_day(200, 2) * 2
        result = dispatch(load, utc_months(len(load)), lossless(60, 120), rule)
        assert result.month_targets_kw == [150.0]
        assert max(result.grid_kw) == pytest.approx(150)

    def test_a_small_battery_still_cuts_what_it_can(self) -> None:
        rule = DispatchRule(150.0, None, shave_peaks=False, self_consumption=False)
        load = spike_day(200, 2)
        result = dispatch(load, utc_months(len(load)), lossless(60, 50), rule)
        # 50 kWh covers one hour of the 50 kW excess: the second hour stays at 200 kW.
        assert max(result.grid_kw) == pytest.approx(200)
        assert sum(1 for grid in result.grid_kw if grid > 150 + 1e-6) == 4

    def test_demand_charges_shave_below_the_limit(self) -> None:
        rule = DispatchRule(180.0, None, shave_peaks=True, self_consumption=False)
        load = spike_day(200, 2)
        result = dispatch(load, utc_months(len(load)), lossless(150, 200), rule)
        assert result.month_targets_kw[0] == pytest.approx(100, abs=0.01)


class TestPv:
    def test_without_a_battery_export_over_the_limit_is_curtailed(self) -> None:
        net = solar_day(300)  # surplus up to 200 kW at noon
        baseline = without_battery(net, 50.0)
        assert min(baseline.grid_kw) == pytest.approx(-50)
        assert max(baseline.curtailed_kw) == pytest.approx(150)

    def test_the_battery_stores_what_the_export_limit_would_waste(self) -> None:
        net = solar_day(300) * 2
        room = pv_room_kwh(net, [0] * 96 + [1] * 96, 50.0)
        rule = DispatchRule(None, 50.0, shave_peaks=False, self_consumption=True)
        spec = lossless(200, 2000)
        result = dispatch(net, utc_months(len(net)), spec, rule, room)
        baseline = without_battery(net, 50.0)
        assert sum(result.curtailed_kw) == pytest.approx(0, abs=1e-6)
        assert sum(baseline.curtailed_kw) > 0
        assert min(result.grid_kw) >= -50 - 1e-6

    def test_room_is_left_for_the_noon_overflow(self) -> None:
        # A battery that is full in the morning would waste the noon overflow: the room rule
        # keeps exportable morning PV out, so the overflow fits.
        net = solar_day(300)
        overflow_kwh = sum(max(0.0, -value - 50) for value in net) * SIZING_SLOT_HOURS
        room = pv_room_kwh(net, [0] * len(net), 50.0)
        assert room[0] == pytest.approx(overflow_kwh)
        rule = DispatchRule(None, 50.0, shave_peaks=False, self_consumption=True)
        spec = BatterySpec(200, overflow_kwh * 1.05, 0.0, 1.0, 1.0)
        start_empty = dispatch(net, utc_months(len(net)), spec, rule, room)
        assert sum(start_empty.curtailed_kw) * SIZING_SLOT_HOURS < 0.05 * overflow_kwh

    def test_self_consumption_covers_the_evening_from_stored_pv(self) -> None:
        net = solar_day(300) * 2
        rule = DispatchRule(None, None, shave_peaks=False, self_consumption=True)
        result = dispatch(net, utc_months(len(net)), lossless(100, 500), rule)
        evening = range(96 + 20 * SLOTS_PER_HOUR, 96 + 22 * SLOTS_PER_HOUR)
        assert all(result.grid_kw[index] == pytest.approx(0) for index in evening)
        # It never charges from the grid: charging only while there is surplus.
        assert all(
            battery >= 0 or value < 0 for battery, value in zip(result.battery_kw, net, strict=True)
        )


class TestPvFirstWithALimit:
    def test_the_battery_empties_on_the_load_and_takes_the_next_days_overflow(self) -> None:
        # Import limit far above the load: without PV first the battery would stay full all
        # year and waste every day's overflow. With it, it covers the night from stored PV.
        net = solar_day(300) * 3
        days = [0] * 96 + [1] * 96 + [2] * 96
        room = pv_room_kwh(net, days, 50.0)
        rule = DispatchRule(1000.0, 50.0, shave_peaks=False, self_consumption=False, pv_first=True)
        result = dispatch(net, utc_months(len(net)), lossless(200, 2000), rule, room)
        baseline = without_battery(net, 50.0)
        assert sum(result.curtailed_kw) < 0.05 * sum(baseline.curtailed_kw)
        assert min(result.soc_kwh) < 0.5 * 2000

    def test_it_keeps_a_reserve_for_the_import_limit(self) -> None:
        # The evening spike needs 100 kW for 2 h over the limit: the battery keeps 200 kWh
        # through the day for it, even though it covers the rest of the load from PV.
        net = [value + (200 if 72 <= slot < 80 else 0) for slot, value in enumerate(solar_day(300))]
        rule = DispatchRule(200.0, None, shave_peaks=False, self_consumption=False, pv_first=True)
        result = dispatch(net * 2, utc_months(len(net) * 2), lossless(150, 400), rule)
        assert max(result.grid_kw) <= 200 + 1e-6


class TestSizeVerdict:
    """Why a size fell short: at full power, or empty (import) / full (export)."""

    LIMITS = GridLimits(import_limit_kw=100, export_limit_kw=0)

    def verdict(self, net: list[float], power_kw: float, energy_kwh: float) -> SizeVerdict:
        spec = BatterySpec(power_kw, energy_kwh, 0.0, 1.0, 1.0)
        rule = DispatchRule(100, 0, shave_peaks=False, self_consumption=False, pv_first=True)
        months = [BillingMonth("2025-01", 0, len(net), month_of_year=0, days_in_month=31)]
        run = dispatch(net, months, spec, rule)
        start = datetime(2025, 1, 1, tzinfo=UTC)
        times = [start + timedelta(minutes=15 * slot) for slot in range(len(net))]
        labels = ["2025-01-01"] * len(net)
        outcome = site_outcome(run, None, self.LIMITS, labels, 1.0)
        result = size_verdict(run, spec, self.LIMITS, outcome, times, labels, 1.0)
        assert result is not None
        return result

    def test_too_little_power(self) -> None:
        result = self.verdict([150.0] * 4, power_kw=20, energy_kwh=1000)
        assert not result.meets_limits
        assert result.import_shortfall is not None
        assert result.import_shortfall.worst_cause == "power"
        assert result.import_shortfall.worst_kw == pytest.approx(30)
        assert result.import_shortfall.hours_power == pytest.approx(1.0)

    def test_too_little_energy(self) -> None:
        # 50 kW over for an hour is 50 kWh; 25 kWh runs out halfway.
        result = self.verdict([150.0] * 4, power_kw=100, energy_kwh=25)
        assert result.import_shortfall is not None
        assert result.import_shortfall.worst_cause == "energy"
        assert result.import_shortfall.hours_energy == pytest.approx(0.5)
        assert result.import_shortfall.worst_day_kwh == pytest.approx(25)
        assert result.hold_day_kwh == pytest.approx(25)

    def test_a_full_battery_curtails_pv_over_the_export_limit(self) -> None:
        result = self.verdict([-40.0] * 4, power_kw=100, energy_kwh=10)
        assert result.import_shortfall is None
        assert result.curtailment_shortfall is not None
        assert result.curtailment_shortfall.worst_cause == "energy"

    def test_a_size_that_stores_the_pv_reports_how_much(self) -> None:
        # An hour 50 kW over the import limit uses 50 kWh of the full 100; then an hour of 40 kW
        # over the export limit (40 kWh) fits in that room.
        result = self.verdict([150.0] * 4 + [-40.0] * 4, power_kw=100, energy_kwh=100)
        assert result.curtailment_shortfall is None
        assert result.store_peak_kw == pytest.approx(40)
        assert result.store_day_kwh == pytest.approx(40)
        assert result.storable_kwh == pytest.approx(100)

    def test_a_size_that_holds_has_no_shortfall(self) -> None:
        result = self.verdict([150.0] * 4, power_kw=100, energy_kwh=100)
        assert result.meets_limits
        assert result.import_shortfall is None
        assert result.hold_peak_kw == pytest.approx(50)
        assert result.hold_day_kwh == pytest.approx(50)
        assert result.deliverable_kwh == pytest.approx(100)
