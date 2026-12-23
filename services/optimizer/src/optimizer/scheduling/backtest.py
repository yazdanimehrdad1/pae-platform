"""A backtest on history: every policy runs over the same actual load and PV, seeing only a
day-ahead persistence forecast (the same slot one day earlier), and is scored against no battery,
a perfect forecast and perfect hindsight. The first day is warm-up for the forecast and isn't
scored. Every run is then billed in full with the tariff library's bill. Pure: the caller loads
the history and the tariff version."""

import dataclasses
from collections.abc import Sequence
from datetime import datetime

from optimizer.constants.scheduling import (
    SCHEDULING_BACKTEST_DEFAULT_RESOLVE_EVERY_SLOTS,
    SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS,
    SCHEDULING_DEFAULT_HORIZON_SLOTS,
    SCHEDULING_SLOT,
)
from optimizer.scheduling import lp
from optimizer.scheduling.receding_horizon import (
    Forecaster,
    Policy,
    full_period_problem,
    perfect_hindsight,
    run_closed_loop,
)
from optimizer.scheduling.rule_based import rule_based
from optimizer.schemas.scheduling import (
    BacktestResult,
    BacktestRun,
    BacktestRunName,
    BatteryUnit,
    ReplanProblem,
    Schedule,
    ScheduleProblem,
    SiteLimits,
    SiteTariff,
    SolvedLp,
)
from optimizer.tariffs.bill import billing_calendar, monthly_bills
from optimizer.utils.exceptions import SchedulingInputError


def persistence_forecaster(
    history_load_kw: Sequence[float],
    history_pv_kw: Sequence[float],
    lag_slots: int = SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS,
) -> Forecaster:
    """Forecast scored slot `first + offset` (scored slot 0 = history slot `lag_slots`) as the
    history `lag_slots` earlier. Forecasting further ahead than the lag repeats the last known
    day, as a day-ahead forecast issued at `first` would."""

    def forecast(first: int, count: int) -> tuple[list[float], list[float]]:
        load: list[float] = []
        pv: list[float] = []
        for offset in range(count):
            # The newest history the forecast may see is the slot before `first` (history index
            # first + lag - 1); slots further out wrap back by whole lags.
            lagged = first + offset
            while lagged >= first + lag_slots:
                lagged -= lag_slots
            load.append(history_load_kw[lagged])
            pv.append(history_pv_kw[lagged])
        return load, pv

    return forecast


def run_backtest(
    history_start: datetime,
    history_load_kw: Sequence[float],
    history_pv_kw: Sequence[float],
    batteries: Sequence[BatteryUnit],
    initial_soc_kwh: Sequence[float],
    tariff: SiteTariff,
    limits: SiteLimits,
    degradation_cost_per_kwh: float = 0.0,
    terminal_energy_value_per_kwh: float = 0.0,
    horizon_slots: int = SCHEDULING_DEFAULT_HORIZON_SLOTS,
    resolve_every_slots: int = SCHEDULING_BACKTEST_DEFAULT_RESOLVE_EVERY_SLOTS,
) -> BacktestResult:
    lag = SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS
    if len(history_load_kw) != len(history_pv_kw):
        raise SchedulingInputError("load and PV history need the same number of slots")
    if len(history_load_kw) <= lag:
        raise SchedulingInputError("a backtest needs more than one day of history")
    if not batteries:
        raise SchedulingInputError("a backtest needs at least one battery")

    scored_start = history_start + SCHEDULING_SLOT * lag
    actual = full_period_problem(
        scored_start,
        history_load_kw[lag:],
        history_pv_kw[lag:],
        batteries,
        initial_soc_kwh,
        tariff,
        limits,
        degradation_cost_per_kwh,
        terminal_energy_value_per_kwh,
    )

    calendar = billing_calendar(scored_start, len(actual.load_kw), tariff.zone, tariff.body)

    def billed(name: BacktestRunName, schedule: Schedule, solve_count: int) -> BacktestRun:
        grid_kw = [
            grid_import - grid_export
            for grid_import, grid_export in zip(
                schedule.grid_import_kw, schedule.grid_export_kw, strict=True
            )
        ]
        bills = monthly_bills(grid_kw, calendar, tariff.body)
        return BacktestRun(
            name=name,
            schedule=schedule,
            solve_count=solve_count,
            bill_total=sum(bill.total for bill in bills),
        )

    def closed_loop(name: BacktestRunName, forecast: Forecaster, policy: Policy) -> BacktestRun:
        result = run_closed_loop(
            actual, forecast, policy, tariff, horizon_slots, resolve_every_slots
        )
        return billed(name, result.schedule, result.solve_count)

    persistence = persistence_forecaster(history_load_kw, history_pv_kw, lag)

    def perfect(first: int, count: int) -> tuple[Sequence[float], Sequence[float]]:
        return actual.load_kw[first : first + count], actual.pv_kw[first : first + count]

    return BacktestResult(
        start=scored_start,
        slot_count=len(actual.load_kw),
        notes=tuple(_notes(tariff) + calendar.notes),
        no_battery=billed("no_battery", lp.solve_lp(_without_batteries(actual)), 1),
        rule_based=closed_loop("rule_based", persistence, rule_based),
        lp_persistence=closed_loop("lp_persistence", persistence, lp.solve_lp),
        lp_perfect_forecast=closed_loop("lp_perfect_forecast", perfect, lp.solve_lp),
        perfect_hindsight=billed("perfect_hindsight", perfect_hindsight(actual), 1),
    )


def replan_problem(
    history_start: datetime,
    history_load_kw: Sequence[float],
    history_pv_kw: Sequence[float],
    batteries: Sequence[BatteryUnit],
    initial_soc_kwh: Sequence[float],
    tariff: SiteTariff,
    limits: SiteLimits,
    solve_index: int,
    degradation_cost_per_kwh: float = 0.0,
    terminal_energy_value_per_kwh: float = 0.0,
    horizon_slots: int = SCHEDULING_DEFAULT_HORIZON_SLOTS,
    resolve_every_slots: int = SCHEDULING_BACKTEST_DEFAULT_RESOLVE_EVERY_SLOTS,
) -> ReplanProblem:
    """The problem `run_backtest`'s `lp_persistence` run solved at its `solve_index`-th re-plan,
    with the state of charge and month-to-date peaks the earlier re-plans left. Replays the run
    only up to that re-plan: data past its horizon can't change it."""
    lag = SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS
    if len(history_load_kw) != len(history_pv_kw):
        raise SchedulingInputError("load and PV history need the same number of slots")
    scored_slots = len(history_load_kw) - lag
    if scored_slots <= 0:
        raise SchedulingInputError("a backtest needs more than one day of history")
    solve_count = -(-scored_slots // resolve_every_slots)
    if not 0 <= solve_index < solve_count:
        raise SchedulingInputError(f"the run has re-plans 0 to {solve_count - 1}")

    # Slots the run reaches by the end of this re-plan's horizon; the horizon only shrinks at the
    # real end of the data, as in the full run.
    reach = min(solve_index * resolve_every_slots + horizon_slots, scored_slots)
    scored_start = history_start + SCHEDULING_SLOT * lag
    actual = full_period_problem(
        scored_start,
        history_load_kw[lag : lag + reach],
        history_pv_kw[lag : lag + reach],
        batteries,
        initial_soc_kwh,
        tariff,
        limits,
        degradation_cost_per_kwh,
        terminal_energy_value_per_kwh,
    )
    seen: list[tuple[ScheduleProblem, SolvedLp]] = []

    def recording(problem: ScheduleProblem) -> Schedule:
        solved = lp.solve_lp_reported(problem)
        seen.append((problem, solved))
        return solved.schedule

    persistence = persistence_forecaster(history_load_kw, history_pv_kw, lag)
    run_closed_loop(actual, persistence, recording, tariff, horizon_slots, resolve_every_slots)
    problem, solved = seen[solve_index]
    whole_run = full_period_problem(
        scored_start,
        history_load_kw[lag:],
        history_pv_kw[lag:],
        batteries,
        initial_soc_kwh,
        tariff,
        limits,
    )
    return ReplanProblem(
        problem=problem,
        solution=solved.schedule,
        report=solved.report,
        solve_count=solve_count,
        run=whole_run,
    )


def _without_batteries(problem: ScheduleProblem) -> ScheduleProblem:
    return dataclasses.replace(problem, batteries=(), initial_soc_kwh=())


def _notes(tariff: SiteTariff) -> list[str]:
    body = tariff.body
    tiered = [
        name
        for name, charge in (
            ("energy", body.energy),
            ("demand", body.demand),
            ("flat demand", body.flat_demand),
        )
        if charge is not None and any(len(tiers) > 1 for tiers in charge.periods)
    ]
    if not tiered:
        return []
    return [
        "The dispatch prices each period at its first tier (" + ", ".join(tiered) + " tiers are "
        "billed in full afterwards)."
    ]
