"""The rolling horizon in closed loop: with a perfect forecast it matches perfect hindsight; with
forecast error it can't beat it, and the batteries stay inside their limits."""

from collections.abc import Sequence

import pytest
from scheduling_helpers import battery, hours, problem, tou_tariff, with_export

from optimizer.scheduling.lp import solve_lp
from optimizer.scheduling.plant import apply_slot
from optimizer.scheduling.receding_horizon import Forecaster, perfect_hindsight, run_closed_loop
from optimizer.scheduling.rule_based import rule_based
from optimizer.schemas.scheduling import ScheduleProblem, SiteLimits
from optimizer.utils.exceptions import SchedulingInputError

TARIFF = with_export(tou_tariff(off_peak=0.15, on_peak=0.45, first_hour=4, end_hour=6), 0.03)
LOAD = hours(80, 2) + hours(150, 2) + hours(200, 2) + hours(90, 2)
PV = hours(0, 2) + hours(120, 2) + hours(0, 4)


def series_forecast(load: Sequence[float], pv: Sequence[float]) -> Forecaster:
    def forecast(first: int, count: int) -> tuple[Sequence[float], Sequence[float]]:
        return load[first : first + count], pv[first : first + count]

    return forecast


def case() -> ScheduleProblem:
    return problem(
        LOAD,
        PV,
        batteries=[battery(power_kw=100, energy_kwh=200, efficiency=0.95)],
        soc_kwh=[100],
        tariff=TARIFF,
        terminal_energy_value_per_kwh=0.1,
    )


def test_perfect_forecast_matches_hindsight() -> None:
    actual = case()
    result = run_closed_loop(actual, series_forecast(LOAD, PV), solve_lp, TARIFF, horizon_slots=32)
    assert result.solve_count == len(LOAD)
    assert result.schedule.cost.objective == pytest.approx(
        perfect_hindsight(actual).cost.objective, abs=1e-3
    )


def test_forecast_error_costs_money_but_stays_safe() -> None:
    actual = case()
    # The forecast misses the evening peak and sees 30% more PV than arrives.
    wrong_load = hours(80, 2) + hours(150, 2) + hours(120, 2) + hours(90, 2)
    wrong_pv = [value * 1.3 for value in PV]
    result = run_closed_loop(actual, series_forecast(wrong_load, wrong_pv), solve_lp, TARIFF)
    best = perfect_hindsight(actual).cost.objective
    assert result.schedule.cost.objective >= best - 1e-6
    bess = actual.batteries[0]
    assert all(
        bess.min_kwh - 1e-6 <= soc <= bess.max_kwh + 1e-6 for soc in result.schedule.soc_kwh[0]
    )


def test_rule_based_plugs_into_the_same_loop() -> None:
    actual = case()
    result = run_closed_loop(
        actual, series_forecast(LOAD, PV), rule_based, TARIFF, resolve_every_slots=4
    )
    assert result.solve_count == len(LOAD) // 4
    assert result.schedule.policy == "closed_loop:rule_based"


def test_plant_clamps_what_the_battery_cannot_deliver() -> None:
    bess = battery(power_kw=100, energy_kwh=100)
    outcome = apply_slot([bess], [10.0], [100.0], load_kw=100, pv_kw=0, limits=SiteLimits())
    assert outcome.battery_kw == pytest.approx((40.0,))  # 10 kWh in a quarter hour
    assert outcome.soc_kwh == pytest.approx((0.0,))


def test_plant_curtails_over_the_export_limit() -> None:
    outcome = apply_slot([], [], [], load_kw=0, pv_kw=300, limits=SiteLimits(export_limit_kw=100))
    assert outcome.pv_curtailed_kw == pytest.approx(200)


def test_bad_horizons_are_refused() -> None:
    with pytest.raises(SchedulingInputError):
        run_closed_loop(case(), series_forecast(LOAD, PV), solve_lp, TARIFF, horizon_slots=0)
    with pytest.raises(SchedulingInputError):
        run_closed_loop(
            case(),
            series_forecast(LOAD, PV),
            solve_lp,
            TARIFF,
            horizon_slots=4,
            resolve_every_slots=8,
        )
