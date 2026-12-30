"""The LP (C1) and the rule-based baseline (C0) on cases with a known best answer: TOU arbitrage,
demand charges, PV self-consumption, export and import limits."""

from dataclasses import replace

import pytest
from scheduling_helpers import (
    SLOTS_PER_HOUR,
    battery,
    flat_tariff,
    hours,
    problem,
    tou_tariff,
    with_export,
)

from optimizer.scheduling.lp import solve_lp
from optimizer.scheduling.rule_based import rule_based
from optimizer.scheduling.tariff import FLAT_DEMAND_CHARGE
from optimizer.schemas.scheduling import SiteLimits, SiteTariff
from optimizer.utils.exceptions import SchedulingInputError


def cheap_then_expensive() -> SiteTariff:
    """0.1 for the first hour of the day (UTC), 0.5 after it."""
    return tou_tariff(off_peak=0.5, on_peak=0.1, first_hour=0, end_hour=1)


class TestLp:
    def test_tou_arbitrage(self) -> None:
        schedule = solve_lp(
            problem(
                hours(100, 2), batteries=[battery()], soc_kwh=[0], tariff=cheap_then_expensive()
            )
        )
        # Charge 100 kWh in the cheap hour, cover the whole expensive hour.
        assert schedule.battery_kw[0][:SLOTS_PER_HOUR] == pytest.approx([-100] * 4)
        assert schedule.battery_kw[0][SLOTS_PER_HOUR:] == pytest.approx([100] * 4)
        assert schedule.cost.total == pytest.approx(200 * 1 * 0.1)

    def test_demand_charge_shaves_the_spike(self) -> None:
        # 100 kW base, 200 kW for 2 h: 200 kWh of battery holds import at 100 kW.
        load = hours(100, 4) + hours(200, 2) + hours(100, 4)
        schedule = solve_lp(
            problem(
                load,
                batteries=[battery(power_kw=150, energy_kwh=200)],
                soc_kwh=[200],
                tariff=flat_tariff(demand_rate=10),
            )
        )
        assert max(schedule.grid_import_kw) == pytest.approx(100, abs=1e-4)
        assert schedule.demand_peaks_kw[(FLAT_DEMAND_CHARGE, "2026-06")] == pytest.approx(
            100, abs=1e-4
        )

    def test_month_to_date_peak_is_already_paid_for(self) -> None:
        load = hours(100, 4) + hours(200, 2)
        base = problem(
            load,
            batteries=[battery(power_kw=150, energy_kwh=200)],
            soc_kwh=[200],
            tariff=flat_tariff(demand_rate=10),
            terminal_energy_value_per_kwh=0.2,  # stored energy is worth more than the import
        )
        with_peak = replace(base, month_to_date_peaks_kw={(FLAT_DEMAND_CHARGE, "2026-06"): 160.0})
        schedule = solve_lp(with_peak)
        # Shaves to the 160 kW already set this month, not lower: no new charge, energy kept.
        assert max(schedule.grid_import_kw) == pytest.approx(160, abs=1e-4)
        assert schedule.cost.demand_charge_increase == pytest.approx(0, abs=1e-3)

    def test_pv_self_consumption(self) -> None:
        # 2 h of 100 kW PV surplus, then 2 h of 100 kW load with no PV; import 0.3, export 0.05.
        load = hours(100, 4)
        pv = hours(200, 1) + hours(0, 3)
        schedule = solve_lp(
            problem(
                load,
                pv,
                batteries=[battery()],
                soc_kwh=[0],
                tariff=flat_tariff(import_price=0.3, export_price=0.05),
            )
        )
        assert sum(schedule.grid_export_kw) == pytest.approx(0, abs=1e-4)
        assert sum(schedule.grid_import_kw) / SLOTS_PER_HOUR == pytest.approx(200, abs=1e-3)

    def test_export_limit_curtails_pv(self) -> None:
        schedule = solve_lp(
            problem(
                hours(0, 1),
                hours(300, 1),
                batteries=[battery()],
                soc_kwh=[100],  # full: can't absorb
                tariff=flat_tariff(export_price=0.05),
                limits=SiteLimits(export_limit_kw=100),
            )
        )
        assert schedule.grid_export_kw == pytest.approx([100] * 4)
        assert schedule.pv_curtailed_kw == pytest.approx([200] * 4)

    def test_import_limit_is_soft(self) -> None:
        schedule = solve_lp(
            problem(
                hours(300, 1),
                batteries=[battery(power_kw=50, energy_kwh=100)],
                soc_kwh=[100],
                limits=SiteLimits(import_limit_kw=200),
            )
        )
        # The battery gives all 50 kW; the other 50 kW over the limit is reported, not refused.
        assert schedule.import_limit_excess_kw == pytest.approx([50] * 4)

    def test_no_battery(self) -> None:
        schedule = solve_lp(problem(hours(100, 1)))
        assert schedule.battery_kw == ()
        assert schedule.cost.total == pytest.approx(100 * 0.1)

    def test_two_batteries_share_the_work(self) -> None:
        schedule = solve_lp(
            problem(
                hours(100, 2),
                batteries=[battery(power_kw=50, asset_id="a"), battery(power_kw=50, asset_id="b")],
                soc_kwh=[0, 0],
                tariff=cheap_then_expensive(),
            )
        )
        assert schedule.cost.total == pytest.approx(200 * 0.1)
        for soc in schedule.soc_kwh:
            assert soc[-1] == pytest.approx(0, abs=1e-4)


class TestRuleBased:
    def test_tou_arbitrage(self) -> None:
        schedule = rule_based(
            problem(
                hours(100, 2), batteries=[battery()], soc_kwh=[0], tariff=cheap_then_expensive()
            )
        )
        assert schedule.cost.total == pytest.approx(200 * 0.1)

    def test_surplus_charges_then_covers_load(self) -> None:
        schedule = rule_based(
            problem(
                hours(100, 4),
                hours(200, 1) + hours(0, 3),
                batteries=[battery()],
                soc_kwh=[0],
                tariff=flat_tariff(import_price=0.3, export_price=0.05),
            )
        )
        assert schedule.soc_kwh[0][SLOTS_PER_HOUR - 1] == pytest.approx(100)
        assert sum(schedule.grid_export_kw) == pytest.approx(0)
        assert sum(schedule.grid_import_kw) / SLOTS_PER_HOUR == pytest.approx(200)

    def test_holds_the_peak_target(self) -> None:
        load = hours(100, 4) + hours(200, 2) + hours(100, 4)
        schedule = rule_based(
            problem(
                load,
                batteries=[battery(power_kw=150, energy_kwh=200)],
                soc_kwh=[200],
                tariff=flat_tariff(demand_rate=10),
            )
        )
        # With a flat price the rules cover load from the start and run empty before the spike:
        # the LP's 100 kW is the better plan.
        assert max(schedule.grid_import_kw) > 100


def test_lp_never_costs_more_than_the_rules() -> None:
    load = hours(80, 6) + hours(220, 3) + hours(120, 6) + hours(90, 9)
    pv = hours(0, 6) + hours(150, 6) + hours(0, 12)
    tariff = with_export(tou_tariff(off_peak=0.15, on_peak=0.45, first_hour=16, end_hour=21), 0.03)
    case = problem(
        load,
        pv,
        batteries=[battery(power_kw=100, energy_kwh=300, efficiency=0.95)],
        soc_kwh=[150],
        tariff=tariff,
        degradation_cost_per_kwh=0.02,
        terminal_energy_value_per_kwh=0.1,
    )
    assert solve_lp(case).cost.objective <= rule_based(case).cost.objective + 1e-6


def test_inconsistent_problems_are_refused() -> None:
    with pytest.raises(SchedulingInputError):
        problem(hours(100, 1), batteries=[battery()], soc_kwh=[150])  # above max SOC
    with pytest.raises(SchedulingInputError):
        problem(hours(100, 1), pv_kw=hours(0, 2))  # lengths differ


def test_a_reused_lp_shape_carries_nothing_between_solves() -> None:
    # Same shape (slots, one battery, one demand period), different numbers: the cached LP must
    # give each problem its own answer.
    spiky = problem(
        hours(50, 2) + hours(150, 1) + hours(50, 1),
        batteries=[battery(100, 100)],
        soc_kwh=[100.0],
        tariff=flat_tariff(demand_rate=10.0),
    )
    flat = problem(
        hours(80, 4),
        batteries=[battery(100, 100)],
        soc_kwh=[0.0],
        tariff=flat_tariff(demand_rate=1.0),
    )
    first = solve_lp(spiky)
    solve_lp(flat)
    assert solve_lp(spiky) == first
