"""The formulation page's LP: it describes exactly the constraints the compiled LP has, with the
problem's own numbers, and a re-plan's problem is the one the backtest's on-site run solved."""

import dataclasses
from datetime import UTC, datetime

import pytest
from scheduling_helpers import START, battery, flat_tariff, hours, problem, tou_tariff

from optimizer.constants.scheduling import SCHEDULING_SLOT, SCHEDULING_SLOTS_PER_DAY
from optimizer.scheduling.backtest import replan_problem, run_backtest
from optimizer.scheduling.formulation import describe_dispatch_lp, described_group_count
from optimizer.scheduling.lp import compiled_constraint_count, solve_lp_reported
from optimizer.scheduling.receding_horizon import full_period_problem
from optimizer.schemas.scheduling import (
    ScheduleProblem,
    SimultaneousUse,
    SiteLimits,
    SolveContext,
)
from optimizer.utils.exceptions import SchedulingInputError

DAY = SCHEDULING_SLOTS_PER_DAY
CONTEXT = SolveContext(solve_index=0, solve_count=1, resolve_every_minutes=60, timezone="UTC")


def across_a_month_end() -> ScheduleProblem:
    """A flat demand charge over a horizon that crosses into the next month: two periods."""
    return full_period_problem(
        datetime(2026, 6, 30, 20, tzinfo=UTC),
        hours(80.0, 8),
        hours(10.0, 8),
        [battery(), battery(asset_id="bess2")],
        [50.0, 50.0],
        flat_tariff(demand_rate=12.0),
        SiteLimits(import_limit_kw=60.0, export_limit_kw=0.0),
        degradation_cost_per_kwh=0.01,
        terminal_energy_value_per_kwh=0.1,
    )


@pytest.mark.parametrize(
    "shape",
    [
        problem(hours(50.0, 4)),  # no battery, no limit, no demand charge
        problem(hours(50.0, 4), batteries=[battery()], soc_kwh=[50.0]),
        problem(
            hours(50.0, 4),
            batteries=[battery()],
            soc_kwh=[50.0],
            limits=SiteLimits(import_limit_kw=40.0),
        ),
        across_a_month_end(),
    ],
)
def test_the_description_covers_every_constraint_of_the_compiled_lp(
    shape: ScheduleProblem,
) -> None:
    assert described_group_count(shape) == compiled_constraint_count(shape)


def test_the_solver_proves_the_minimum_is_global() -> None:
    lp_problem = across_a_month_end()
    solved = solve_lp_reported(lp_problem)
    optimality = describe_dispatch_lp(
        lp_problem, solved.schedule, solved.report, CONTEXT, lp_problem
    ).optimality

    assert optimality.status == "optimal"
    assert optimality.solver == "HIGHS"
    assert optimality.proven_optimal
    assert [check.name for check in optimality.checks] == [
        "Duality gap",
        "Primal infeasibility",
        "Dual infeasibility",
    ]
    assert all(check.passed for check in optimality.checks)
    assert optimality.relaxation_exact
    assert optimality.simultaneous == []


def test_a_loose_or_unreported_answer_is_not_proven() -> None:
    lp_problem = across_a_month_end()
    solved = solve_lp_reported(lp_problem)
    inaccurate = dataclasses.replace(solved.report, status="optimal_inaccurate")
    unreported = dataclasses.replace(solved.report, primal_dual_gap=None)

    loose = describe_dispatch_lp(
        lp_problem, solved.schedule, inaccurate, CONTEXT, lp_problem
    ).optimality
    blind = describe_dispatch_lp(
        lp_problem, solved.schedule, unreported, CONTEXT, lp_problem
    ).optimality

    assert not loose.proven_optimal
    assert any("optimal_inaccurate" in line for line in loose.explanation)
    assert not blind.proven_optimal
    assert blind.checks[0].passed is None


def test_charging_and_discharging_at_once_is_reported_by_battery_name() -> None:
    lp_problem = across_a_month_end()
    solved = solve_lp_reported(lp_problem)
    both = SimultaneousUse(battery=1, slot=7, charge_kw=20.0, discharge_kw=5.0)
    report = dataclasses.replace(solved.report, simultaneous=(both,))

    optimality = describe_dispatch_lp(
        lp_problem, solved.schedule, report, CONTEXT, lp_problem
    ).optimality

    assert not optimality.relaxation_exact
    assert optimality.simultaneous[0].battery == "bess2"
    assert optimality.simultaneous[0].slot == 7


def test_constraints_carry_the_problems_numbers() -> None:
    lp_problem = across_a_month_end()
    solved = solve_lp_reported(lp_problem)
    formulation = describe_dispatch_lp(
        lp_problem, solved.schedule, solved.report, CONTEXT, lp_problem
    )
    by_name = {constraint.name: constraint for constraint in formulation.constraints}

    assert by_name["Battery power"].instances[0].text == "charge[0,0] + discharge[0,0] ≤ 100"
    assert by_name["Import limit (soft)"].instances[3].text == (
        "grid_import[3] ≤ 60 + import_excess[3]"
    )
    balance = by_name["Power balance at the grid connection"].instances[0].text
    assert balance.startswith("grid_import[0] − grid_export[0] = 80 − ( 10 − curtailed[0] )")
    assert [period.billing_month for period in formulation.demand_periods] == [
        "2026-06",
        "2026-07",
    ]
    # 20:00 to midnight UTC is 16 slots in June; the other 16 are in July.
    assert len(formulation.demand_periods[0].slots) == 16
    assert len(by_name["Demand peak: every import in its hours"].instances) == 32
    assert formulation.series.times[1] == lp_problem.start + SCHEDULING_SLOT
    assert formulation.objective_value == pytest.approx(
        sum(term.value or 0.0 for term in formulation.objective)
    )


def test_a_replan_is_the_problem_the_on_site_run_solved() -> None:
    evening = [150.0 if 17 * 4 <= slot < 21 * 4 else 50.0 for slot in range(DAY)]
    history = evening * 3
    tariff = tou_tariff(off_peak=0.10, on_peak=0.40, first_hour=17, end_hour=21)
    arguments = (START, history, [0.0] * len(history), [battery(efficiency=0.95)], [50.0], tariff)
    limits = SiteLimits()
    result = run_backtest(*arguments, limits, horizon_slots=DAY, resolve_every_slots=4)
    run = result.lp_persistence

    replan = replan_problem(*arguments, limits, 30, horizon_slots=DAY, resolve_every_slots=4)

    assert replan.solve_count == run.solve_count == 2 * DAY // 4
    assert replan.problem.start == START + SCHEDULING_SLOT * (DAY + 30 * 4)
    # It starts from the charge the run had after the first 30 re-plans.
    assert replan.problem.initial_soc_kwh[0] == pytest.approx(run.schedule.soc_kwh[0][30 * 4 - 1])
    # The whole run's actual data comes along, for the zoomed-out chart.
    assert replan.run.start == START + SCHEDULING_SLOT * DAY
    assert replan.run.load_kw == tuple(evening * 2)
    with pytest.raises(SchedulingInputError, match="re-plans 0 to 47"):
        replan_problem(*arguments, limits, 48, horizon_slots=DAY, resolve_every_slots=4)
