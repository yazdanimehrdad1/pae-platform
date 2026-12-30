"""SchedulingService: the EMS backtest. Loads the load and PV the way a sizing study does
(`SizingService.profiles`), the tariff version from the library, runs `run_backtest` in a worker
thread and shapes the answer for the page."""

import asyncio
import math
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import TypeVar

from pydantic import BaseModel

from optimizer.constants.scheduling import (
    SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS,
    SCHEDULING_BACKTEST_SERIES_DECIMALS,
    SCHEDULING_SLOT,
    SCHEDULING_SLOT_HOURS,
    SCHEDULING_SLOTS_PER_DAY,
)
from optimizer.interfaces.tariff_store import TariffStore
from optimizer.scheduling.backtest import replan_problem, run_backtest
from optimizer.scheduling.formulation import describe_dispatch_lp
from optimizer.scheduling.tariff import expand_tariff
from optimizer.schemas.backtest import (
    BacktestBattery,
    BacktestCost,
    BacktestRequest,
    BacktestResponse,
    BacktestRun,
    BacktestRunName,
)
from optimizer.schemas.formulation import FormulationRequest, LpFormulation
from optimizer.schemas.scheduling import (
    BacktestInputs,
    BacktestResult,
    BatteryUnit,
    SiteLimits,
    SiteTariff,
    SolveContext,
)
from optimizer.schemas.scheduling import (
    BacktestRun as EngineRun,
)
from optimizer.schemas.sizing import HistorianProfileSource
from optimizer.sizing.profile import Profile
from optimizer.sizing.service import SizingService
from optimizer.utils.exceptions import SchedulingInputError, TariffInputError

# How the page labels each run.
RUN_LABELS: dict[BacktestRunName, str] = {
    "no_battery": "No battery",
    "rule_based": "Rule-based",
    "lp_persistence": "Optimizer (day-ahead forecast)",
    "lp_perfect_forecast": "Optimizer (perfect forecast)",
    "perfect_hindsight": "Perfect hindsight",
}

SourceT = TypeVar("SourceT", bound=BaseModel)


class SchedulingService:
    def __init__(self, sizing: SizingService, tariffs: TariffStore) -> None:
        self._sizing = sizing
        self._tariffs = tariffs

    async def backtest(
        self, request: BacktestRequest, access_token: str | None
    ) -> BacktestResponse:
        inputs = await self._inputs(request, access_token)
        result = await asyncio.to_thread(
            run_backtest,
            inputs.history_start,
            inputs.load_kw,
            inputs.pv_kw,
            inputs.batteries,
            inputs.initial_soc_kwh,
            inputs.tariff,
            inputs.limits,
            request.degradation_cost_per_kwh,
            inputs.terminal_value,
            inputs.horizon_slots,
            inputs.resolve_every_slots,
        )
        notes = [
            *inputs.notes,
            "The forecast is yesterday's same 15 minutes (day-ahead persistence); the first day "
            "is its warm-up and isn't replayed.",
            f"Energy left in the batteries at the end is valued at the mean import price "
            f"({inputs.terminal_value:.3f} $/kWh), so no plan empties them just because the "
            "replay ends.",
            *result.notes,
        ]
        lag = SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS
        return _response(
            request,
            result,
            inputs.tariff.timezone,
            inputs.tariff_name,
            inputs.load_kw[lag:],
            inputs.pv_kw[lag:],
            notes,
        )

    async def formulation(
        self, request: FormulationRequest, access_token: str | None
    ) -> LpFormulation:
        """The dispatch LP the on-site run (persistence forecast) solved at one re-plan."""
        inputs = await self._inputs(request, access_token)
        replan = await asyncio.to_thread(
            replan_problem,
            inputs.history_start,
            inputs.load_kw,
            inputs.pv_kw,
            inputs.batteries,
            inputs.initial_soc_kwh,
            inputs.tariff,
            inputs.limits,
            request.solve_index,
            request.degradation_cost_per_kwh,
            inputs.terminal_value,
            inputs.horizon_slots,
            inputs.resolve_every_slots,
        )
        formulation = describe_dispatch_lp(
            replan.problem,
            replan.solution,
            replan.report,
            SolveContext(
                solve_index=request.solve_index,
                solve_count=replan.solve_count,
                resolve_every_minutes=request.resolve_every_minutes,
                timezone=inputs.tariff.timezone,
            ),
            replan.run,
        )
        formulation.notes = [*inputs.notes, *formulation.notes]
        return formulation

    async def _inputs(self, request: BacktestRequest, access_token: str | None) -> BacktestInputs:
        """The tariff version, the load and PV of the backtest's days plus the warm-up day, and
        the batteries, as the engine takes them."""
        ref = request.tariff
        version = await self._tariffs.get_version(ref.tariff_id, ref.version)
        if version is None:
            raise TariffInputError(f"tariff {ref.tariff_id} has no version {ref.version}")

        lag = SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS
        history_start = request.start - SCHEDULING_SLOT * lag
        history_end = request.start + timedelta(days=request.days)
        slot_count = lag + request.scored_slots
        timezone, load, pv, notes = await self._sizing.profiles(
            request.timezone,
            _windowed(request.load, history_start, history_end),
            None if request.pv is None else _windowed(request.pv, history_start, history_end),
            access_token,
        )
        load_kw = _window(load, history_start, slot_count, "load")
        pv_kw = [0.0] * slot_count if pv is None else _window(pv, history_start, slot_count, "PV")
        if pv is not None and min(pv_kw) < 0:
            pv_kw = [max(value, 0.0) for value in pv_kw]
            notes.append("Negative PV readings (night-time consumption) were read as 0.")

        tariff = SiteTariff(body=version.body, timezone=timezone)
        batteries = [
            _battery_unit(index, battery) for index, battery in enumerate(request.batteries)
        ]
        return BacktestInputs(
            history_start=history_start,
            load_kw=load_kw,
            pv_kw=pv_kw,
            batteries=batteries,
            initial_soc_kwh=[
                _initial_soc(unit, battery)
                for unit, battery in zip(batteries, request.batteries, strict=True)
            ],
            tariff=tariff,
            tariff_name=version.name,
            limits=SiteLimits(request.limits.import_limit_kw, request.limits.export_limit_kw),
            terminal_value=_mean_import_price(tariff, request),
            horizon_slots=request.horizon_hours * SCHEDULING_SLOTS_PER_DAY // 24,
            resolve_every_slots=request.resolve_every_minutes // 15,
            notes=notes,
        )


def _windowed(source: SourceT, start: datetime, end: datetime) -> SourceT:
    """A historian source reads exactly the backtest's days; other sources are sliced after."""
    if isinstance(source, HistorianProfileSource):
        return source.model_copy(update={"start": start, "end": end})
    return source


def _window(profile: Profile, start: datetime, slot_count: int, what: str) -> list[float]:
    first = (start - profile.start) // SCHEDULING_SLOT
    if first < 0 or first + slot_count > len(profile.values_kw):
        raise SchedulingInputError(
            f"the {what} doesn't cover the backtest's days plus the day before: pick dates "
            "inside the data"
        )
    return profile.values_kw[first : first + slot_count]


def _battery_unit(index: int, battery: BacktestBattery) -> BatteryUnit:
    one_way = math.sqrt(battery.round_trip_efficiency_pct / 100)
    return BatteryUnit(
        asset_id=f"{index + 1}:{battery.name}",
        power_kw=battery.power_kw,
        energy_kwh=battery.energy_kwh,
        min_soc_fraction=battery.min_soc_pct / 100,
        max_soc_fraction=battery.max_soc_pct / 100,
        charge_efficiency=one_way,
        discharge_efficiency=one_way,
    )


def _initial_soc(unit: BatteryUnit, battery: BacktestBattery) -> float:
    if battery.initial_soc_pct is None:
        return (unit.min_kwh + unit.max_kwh) / 2
    return unit.energy_kwh * battery.initial_soc_pct / 100


def _mean_import_price(tariff: SiteTariff, request: BacktestRequest) -> float:
    prices = expand_tariff(tariff, request.start, request.scored_slots).import_price_per_kwh
    return max(sum(prices) / len(prices), 0.0)


def _rounded(values: Iterable[float]) -> list[float]:
    return [round(value, SCHEDULING_BACKTEST_SERIES_DECIMALS) for value in values]


def _run(result: BacktestResult, run: EngineRun, capacity_kwh: float) -> BacktestRun:
    schedule = run.schedule
    cost = schedule.cost
    hours = SCHEDULING_SLOT_HOURS
    slots = len(schedule.grid_import_kw)
    battery_kw = [sum(slot) for slot in zip(*schedule.battery_kw, strict=True)] or [0.0] * slots
    soc_kwh = [sum(slot) for slot in zip(*schedule.soc_kwh, strict=True)] or [0.0] * slots
    return BacktestRun(
        name=run.name,
        label=RUN_LABELS[run.name],
        bill_total=round(run.bill_total, 2),
        bill_savings=round(result.bill_savings(run), 2),
        cost=BacktestCost(
            import_energy=cost.import_energy,
            export_revenue=cost.export_revenue,
            demand_charge_increase=cost.demand_charge_increase,
            degradation=cost.degradation,
            terminal_energy_credit=cost.terminal_energy_credit,
            objective=cost.objective,
        ),
        solve_count=run.solve_count,
        import_kwh=sum(schedule.grid_import_kw) * hours,
        export_kwh=sum(schedule.grid_export_kw) * hours,
        peak_import_kw=max(schedule.grid_import_kw),
        pv_curtailed_kwh=sum(schedule.pv_curtailed_kw) * hours,
        discharged_kwh=sum(max(value, 0.0) for value in battery_kw) * hours,
        import_over_limit_kwh=sum(schedule.import_limit_excess_kw) * hours,
        grid_kw=_rounded(
            grid_import - grid_export
            for grid_import, grid_export in zip(
                schedule.grid_import_kw, schedule.grid_export_kw, strict=True
            )
        ),
        battery_kw=_rounded(battery_kw),
        soc_pct=_rounded(100 * value / capacity_kwh for value in soc_kwh),
    )


def _response(
    request: BacktestRequest,
    result: BacktestResult,
    timezone: str,
    tariff_name: str,
    load_kw: list[float],
    pv_kw: list[float],
    notes: list[str],
) -> BacktestResponse:
    capacity = sum(battery.energy_kwh for battery in request.batteries)
    capture = result.capture_fraction
    return BacktestResponse(
        start=result.start,
        slot_count=result.slot_count,
        timezone=timezone,
        tariff=request.tariff,
        tariff_name=tariff_name,
        load_kw=_rounded(load_kw),
        pv_kw=_rounded(pv_kw),
        runs=[
            _run(result, run, capacity)
            for run in (
                result.no_battery,
                result.rule_based,
                result.lp_persistence,
                result.lp_perfect_forecast,
                result.perfect_hindsight,
            )
        ],
        capture_pct=None if capture is None else round(100 * capture, 1),
        forecast_loss=round(result.forecast_loss, 2),
        control_loss=round(result.control_loss, 2),
        notes=notes,
    )
