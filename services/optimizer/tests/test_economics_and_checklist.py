"""Valuing a candidate, and the study checklist."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from optimizer.schemas.sizing import (
    BatteryAssumptions,
    FinanceAssumptions,
    HistorianComponent,
    HistorianProfileSource,
    PeakShavingTariff,
    StudyInputs,
)
from optimizer.sizing.checklist import build_checklist
from optimizer.sizing.economics import capex, value_candidate
from optimizer.sizing.peak_shaving import BatterySpec, dispatch, month_slices

START = datetime(2026, 4, 1, tzinfo=UTC)
TARIFF = PeakShavingTariff(demand_charge_per_kw_month=20, energy_price_per_kwh=0.1)
BATTERY = BatteryAssumptions(
    round_trip_efficiency_pct=100,
    min_soc_pct=0,
    max_soc_pct=100,
    energy_cost_per_kwh=300,
    power_cost_per_kw=100,
    fixed_cost=1000,
    annual_om_pct_of_capex=0,
    annual_capacity_fade_pct=0,
)
FINANCE = FinanceAssumptions(lifetime_years=10, discount_rate_pct=0)


def april_with_one_spike() -> list[float]:
    load = [100.0] * 30 * 96  # all of April, 15-minute slots
    for index in range(48, 56):  # 2 h at 200 kW on 1 April
        load[index] = 200.0
    return load


class TestValueCandidate:
    def test_capex(self) -> None:
        assert capex(50, 100, BATTERY) == 100 * 300 + 50 * 100 + 1000

    def test_a_full_month_shaved_by_50_kw(self) -> None:
        load = april_with_one_spike()
        months = month_slices(START, len(load), ZoneInfo("UTC"))
        spec = BatterySpec(50, 200, 0.0, 1.0, 1.0)
        result = dispatch(load, months, spec)
        valuation = value_candidate(load, months, result, 50, 200, TARIFF, BATTERY, FINANCE)
        candidate = valuation.candidate
        assert valuation.months[0].original_peak_kw == 200
        assert valuation.months[0].shaved_peak_kw == pytest.approx(150)
        assert candidate.annual_demand_savings == pytest.approx(50 * 20 * 12)
        # Lossless: the energy moved in time but the bill's energy part is unchanged.
        assert candidate.annual_energy_cost_change == pytest.approx(0, abs=1e-6)
        assert candidate.npv == pytest.approx(-candidate.capex + 10 * 12_000)
        assert candidate.simple_payback_years == pytest.approx(candidate.capex / 12_000)

    def test_losses_cost_energy(self) -> None:
        load = april_with_one_spike()
        months = month_slices(START, len(load), ZoneInfo("UTC"))
        spec = BatterySpec(50, 200, 0.0, 1.0, 0.81)
        result = dispatch(load, months, spec)
        lossy = BATTERY.model_copy(update={"round_trip_efficiency_pct": 81})
        valuation = value_candidate(load, months, result, 50, 200, TARIFF, lossy, FINANCE)
        assert valuation.candidate.annual_energy_cost_change > 0


class TestChecklist:
    def test_an_empty_study_lists_what_it_needs(self) -> None:
        checklist = build_checklist(StudyInputs())
        statuses = {item.key: item.status for item in checklist.items}
        assert checklist.ready is False
        assert statuses == {
            "load": "missing",
            "history": "missing",
            "tariff": "missing",
            "battery": "missing",
            "finance": "missing",
            "candidates": "ok",
        }

    def test_a_complete_study_with_short_history_warns_but_is_ready(self) -> None:
        inputs = StudyInputs(
            load=HistorianProfileSource(
                site_id=1,
                components=[HistorianComponent(device_id=2, point_id=3)],
                start=START,
                end=START + timedelta(days=60),
            ),
            tariff=TARIFF,
            battery=BATTERY,
            finance=FINANCE,
        )
        checklist = build_checklist(inputs)
        assert checklist.ready is True
        assert {item.key: item.status for item in checklist.items}["history"] == "warning"

    def test_a_zero_demand_charge_warns(self) -> None:
        inputs = StudyInputs(
            tariff=PeakShavingTariff(demand_charge_per_kw_month=0, energy_price_per_kwh=0.1)
        )
        tariff_item = next(item for item in build_checklist(inputs).items if item.key == "tariff")
        assert tariff_item.status == "warning"
