"""Money for a candidate (capex, bill savings, NPV) and the study checklist."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from optimizer.fake_data.tariffs import flat_tariff
from optimizer.schemas.sizing import (
    BatteryAssumptions,
    FinanceAssumptions,
    GridLimits,
    HistorianComponent,
    HistorianProfileSource,
    MonthResult,
    StudyInputs,
)
from optimizer.schemas.tariffs import TariffBody, TariffRef, TariffVersion
from optimizer.sizing.checklist import build_checklist
from optimizer.sizing.dispatch import BatterySpec, DispatchRule, dispatch, without_battery
from optimizer.sizing.economics import Money, annual_bill, capex, month_results, value_money
from optimizer.tariffs.bill import billing_calendar, monthly_bills

START = datetime(2026, 4, 1, tzinfo=UTC)
TARIFF = flat_tariff(demand_per_kw_month=20, energy_per_kwh=0.1)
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


SHAVE = DispatchRule(None, None, shave_peaks=True, self_consumption=False)


def value(
    load: list[float], spec: BatterySpec, battery: BatteryAssumptions
) -> tuple[Money, list[MonthResult]]:
    calendar = billing_calendar(START, len(load), ZoneInfo("UTC"), TARIFF)
    result = dispatch(load, calendar.months, spec, SHAVE)
    baseline = without_battery(load, None)
    before = monthly_bills(load, calendar, TARIFF)
    after = monthly_bills(result.grid_kw, calendar, TARIFF)
    money = value_money(
        annual_bill(before, calendar),
        annual_bill(after, calendar),
        spec.power_kw,
        spec.energy_kwh,
        battery,
        FINANCE,
    )
    return money, month_results(calendar, baseline, result, None, False, before, after)


def version(body: TariffBody, number: int = 1) -> TariffVersion:
    return TariffVersion(
        tariff_id=1, name="Test", version=number, created_at=START, note="", body=body
    )


class TestValueCandidate:
    def test_capex(self) -> None:
        assert capex(50, 100, BATTERY) == 100 * 300 + 50 * 100 + 1000

    def test_a_full_month_shaved_by_50_kw(self) -> None:
        candidate, months = value(
            april_with_one_spike(), BatterySpec(50, 200, 0.0, 1.0, 1.0), BATTERY
        )
        month = months[0]
        assert month.original_peak_kw == 200
        assert month.shaved_peak_kw == pytest.approx(150)
        assert month.demand_savings == pytest.approx(50 * 20)
        assert month.bill_before is not None and month.bill_after is not None
        assert month.bill_before - month.bill_after == pytest.approx(50 * 20)
        assert candidate.annual_demand_savings == pytest.approx(50 * 20 * 12)
        # Lossless: the energy moved in time but the bill's energy part is unchanged.
        assert candidate.annual_energy_cost_change == pytest.approx(0, abs=1e-6)
        assert candidate.capex is not None
        assert candidate.npv == pytest.approx(-candidate.capex + 10 * 12_000)
        assert candidate.simple_payback_years == pytest.approx(candidate.capex / 12_000)

    def test_without_costs_only_the_bill_and_without_a_tariff_only_capex(self) -> None:
        no_costs = BATTERY.model_copy(update={"energy_cost_per_kwh": None})
        candidate, _ = value(april_with_one_spike(), BatterySpec(50, 200, 0.0, 1.0, 1.0), no_costs)
        assert candidate.capex is None and candidate.npv is None
        assert candidate.annual_demand_savings == pytest.approx(50 * 20 * 12)
        only_capex = value_money(None, None, 50, 100, BATTERY, FINANCE)
        assert only_capex == Money(capex=capex(50, 100, BATTERY))

    def test_months_report_import_over_the_limit(self) -> None:
        load = april_with_one_spike()
        calendar = billing_calendar(START, len(load), ZoneInfo("UTC"), None)
        baseline = without_battery(load, None)
        months = month_results(
            calendar, baseline, baseline, GridLimits(import_limit_kw=150), False, None, None
        )
        assert months[0].import_over_limit_kwh == pytest.approx(50 * 2)
        assert months[0].bill_before is None

    def test_losses_cost_energy(self) -> None:
        lossy = BATTERY.model_copy(update={"round_trip_efficiency_pct": 81})
        candidate, _ = value(april_with_one_spike(), BatterySpec(50, 200, 0.0, 1.0, 0.81), lossy)
        assert (candidate.annual_energy_cost_change or 0) > 0


def complete_inputs() -> StudyInputs:
    return StudyInputs(
        load=HistorianProfileSource(
            site_id=1,
            components=[HistorianComponent(device_id=2, point_id=3)],
            start=START,
            end=START + timedelta(days=60),
        ),
        tariff=TariffRef(tariff_id=1, version=1),
        battery=BATTERY,
        finance=FINANCE,
    )


def tariff_status(inputs: StudyInputs, tariff: TariffVersion | None, latest: int | None) -> str:
    items = build_checklist(inputs, tariff, latest).items
    return next(item.status for item in items if item.key == "tariff")


class TestChecklist:
    def test_an_empty_study_needs_only_a_load(self) -> None:
        checklist = build_checklist(StudyInputs(), None, None)
        statuses = {item.key: item.status for item in checklist.items}
        assert checklist.ready is False
        assert statuses == {
            "load": "missing",
            "history": "missing",
            "tariff": "ok",
            "pv": "ok",
            "grid": "ok",
            "battery": "ok",
            "finance": "ok",
            "candidates": "ok",
        }

    def test_a_load_alone_is_ready(self) -> None:
        inputs = StudyInputs(load=complete_inputs().load)
        assert build_checklist(inputs, None, None).ready is True

    def test_the_grid_item_names_the_limits(self) -> None:
        inputs = StudyInputs(grid=GridLimits(import_limit_kw=400, export_limit_kw=0))
        item = next(i for i in build_checklist(inputs, None, None).items if i.key == "grid")
        assert item.detail == "Import at most 400 kW; export at most 0 kW, no PV wasted."

    def test_a_complete_study_with_short_history_warns_but_is_ready(self) -> None:
        checklist = build_checklist(complete_inputs(), version(TARIFF), 1)
        assert checklist.ready is True
        statuses = {item.key: item.status for item in checklist.items}
        assert statuses["history"] == "warning" and statuses["tariff"] == "ok"

    def test_a_tariff_version_that_is_gone_is_missing(self) -> None:
        assert tariff_status(complete_inputs(), None, None) == "missing"

    def test_a_newer_version_warns(self) -> None:
        assert tariff_status(complete_inputs(), version(TARIFF), 2) == "warning"

    def test_no_demand_charge_warns(self) -> None:
        no_demand = flat_tariff(demand_per_kw_month=0, energy_per_kwh=0.1)
        assert tariff_status(complete_inputs(), version(no_demand), 1) == "warning"
