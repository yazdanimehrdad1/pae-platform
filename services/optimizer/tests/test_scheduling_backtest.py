"""The backtest: a persistence forecast that never sees the future, and the cost ladder from no
battery down to perfect hindsight."""

import time

import pytest
from scheduling_helpers import START, battery, flat_tariff, tou_tariff

from optimizer.constants.scheduling import SCHEDULING_SLOTS_PER_DAY
from optimizer.scheduling.backtest import persistence_forecaster, run_backtest
from optimizer.schemas.scheduling import SiteLimits
from optimizer.utils.exceptions import SchedulingInputError

DAY = SCHEDULING_SLOTS_PER_DAY
TOLERANCE = 1e-6

EVENING_PEAK_TARIFF = tou_tariff(off_peak=0.10, on_peak=0.40, first_hour=17, end_hour=21)


def day_of_load(evening_kw: float) -> list[float]:
    return [evening_kw if 17 * 4 <= slot < 21 * 4 else 50.0 for slot in range(DAY)]


def test_persistence_forecast_only_sees_the_past() -> None:
    history = [float(index) for index in range(3 * DAY)]
    forecast = persistence_forecaster(history, history)

    load, _ = forecast(0, 2 * DAY)
    assert load == history[:DAY] * 2  # the day before, repeated past the lag

    load, pv = forecast(5, 3)
    assert load == pv == history[5:8]  # scored slot 5 = history slot 5 + one day, minus a day
    assert max(forecast(DAY, 2 * DAY)[0]) < 2 * DAY  # never past history slot first + lag - 1


def test_identical_days_leave_no_forecast_loss_and_beat_no_battery() -> None:
    load = day_of_load(150.0) * 3
    result = run_backtest(
        START,
        load,
        [0.0] * len(load),
        [battery(100, 200, 0.95)],
        [100.0],
        EVENING_PEAK_TARIFF,
        SiteLimits(),
        resolve_every_slots=8,
    )
    assert result.slot_count == 2 * DAY
    assert result.start == START.replace(day=START.day + 1)
    assert result.forecast_loss == pytest.approx(0, abs=TOLERANCE)
    assert result.savings(result.lp_persistence) > 0
    assert result.bill_savings(result.lp_persistence) > 0
    assert result.savings(result.rule_based) > 0
    capture = result.capture_fraction
    assert capture is not None and 0.9 <= capture <= 1 + TOLERANCE


def test_hindsight_is_the_floor_when_days_differ() -> None:
    load = day_of_load(150.0) + day_of_load(80.0) + day_of_load(220.0) + day_of_load(120.0)
    result = run_backtest(
        START,
        load,
        [0.0] * len(load),
        [battery(100, 200, 0.95)],
        [100.0],
        EVENING_PEAK_TARIFF,
        SiteLimits(),
        resolve_every_slots=8,
    )
    floor = result.perfect_hindsight.schedule.cost.objective
    for run in (result.rule_based, result.lp_persistence, result.lp_perfect_forecast):
        assert run.schedule.cost.objective >= floor - TOLERANCE
    assert result.control_loss >= -TOLERANCE


def test_resolves_hourly_by_default() -> None:
    load = day_of_load(150.0) * 4
    started = time.perf_counter()
    result = run_backtest(
        START,
        load,
        [0.0] * len(load),
        [battery(100, 200, 0.95)],
        [100.0],
        flat_tariff(demand_rate=15.0),
        SiteLimits(),
    )
    elapsed = time.perf_counter() - started
    print(f"3-day backtest: {elapsed:.1f} s, {result.lp_persistence.solve_count} LP solves")
    assert result.lp_persistence.solve_count == 3 * 24


@pytest.mark.parametrize(
    ("load_slots", "batteries", "message"),
    [(DAY, [battery()], "more than one day"), (2 * DAY, [], "at least one battery")],
)
def test_refuses_too_little_history_or_no_battery(
    load_slots: int, batteries: list[object], message: str
) -> None:
    with pytest.raises(SchedulingInputError, match=message):
        run_backtest(
            START,
            [50.0] * load_slots,
            [0.0] * load_slots,
            batteries,  # type: ignore[arg-type]
            [0.0] * len(batteries),
            flat_tariff(),
            SiteLimits(),
        )


def test_every_run_is_billed_with_the_library_bill() -> None:
    # 50 kW all day, scored day = 1200 kWh at $0.10 + a $10/kW flat demand on 50 kW = $620.
    load = [50.0] * (2 * DAY)
    result = run_backtest(
        START,
        load,
        [0.0] * len(load),
        [battery(10, 10)],
        [10.0],
        flat_tariff(import_price=0.10, demand_rate=10.0),
        SiteLimits(),
        resolve_every_slots=DAY,
    )
    assert result.no_battery.bill_total == pytest.approx(620.0)
    assert result.bill_savings(result.perfect_hindsight) > 0
    assert result.notes  # the bill's own notes (holidays as weekdays)
