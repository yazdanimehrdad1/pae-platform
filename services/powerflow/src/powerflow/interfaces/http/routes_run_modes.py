"""Run modes of the active site: run presets (/sim/run-presets, /sim/run-preset: one click sets
auto dispatch and the batteries) and random events (/sim/random-events: event scenarios started
at random times, a few per sim day)."""

from fastapi import APIRouter, Depends

from powerflow.core.random_events import RandomEventsReport, RandomEventsRequest
from powerflow.core.run_presets import (
    BUILTIN_RUN_PRESETS,
    RUN_PRESETS_BY_NAME,
    RunPreset,
    RunPresetRequest,
    RunPresetStatus,
)
from powerflow.errors import NotFoundError
from powerflow.interfaces.base import AdapterContext
from powerflow.interfaces.http.dependencies import get_context
from powerflow.interfaces.http.schemas import ErrorResponse, OpenApiResponses

router = APIRouter(prefix="/sim", tags=["run modes"])
PRESET_ERRORS: OpenApiResponses = {
    404: {"model": ErrorResponse, "description": "No such run preset."},
    422: {"model": ErrorResponse, "description": "Its SOC window doesn't fit a battery."},
}
RANDOM_EVENTS_ERRORS: OpenApiResponses = {
    404: {"model": ErrorResponse, "description": "A named event scenario isn't on the site."},
    422: {
        "model": ErrorResponse,
        "description": "A named scenario doesn't fit the running site, or none is left to draw.",
    },
}


@router.get(
    "/run-presets", response_model=list[RunPreset], summary="The run presets, in the order to offer"
)
async def list_run_presets() -> list[RunPreset]:
    return list(BUILTIN_RUN_PRESETS)


@router.get(
    "/run-preset",
    response_model=RunPresetStatus,
    summary="The run preset in effect; null = manual",
)
async def get_run_preset(context: AdapterContext = Depends(get_context)) -> RunPresetStatus:
    return context.engine.run_preset_status()


@router.put(
    "/run-preset",
    response_model=RunPresetStatus,
    responses=PRESET_ERRORS,
    summary="Apply a run preset, or go back to manual",
    description="A preset: each BESS jumps to a random SOC in its range at its round-trip "
    "efficiency, then auto dispatch starts fresh with its settings. null: manual (nothing in the "
    "run changes). Changing auto dispatch or a battery by hand also returns to manual; activate "
    "and reset do too. Works in any run state.",
)
async def put_run_preset(
    request: RunPresetRequest, context: AdapterContext = Depends(get_context)
) -> RunPresetStatus:
    if request.name is None:
        return context.engine.clear_run_preset()
    preset = RUN_PRESETS_BY_NAME.get(request.name)
    if preset is None:
        raise NotFoundError(f"no run preset {request.name!r}")
    return context.engine.apply_run_preset(preset)


@router.get(
    "/random-events",
    response_model=RandomEventsReport,
    summary="Random events now: on or off, what they draw from and the day's plan",
)
async def get_random_events(context: AdapterContext = Depends(get_context)) -> RandomEventsReport:
    return context.engine.random_events_status()


@router.put(
    "/random-events",
    response_model=RandomEventsReport,
    responses=RANDOM_EVENTS_ERRORS,
    summary="Turn random events on or off",
    description="On: every sim day, `events_per_day` of the site's event scenarios start at "
    "random times (seeded by the site's seed and the day). A scenario still running at its time "
    "is skipped. Turning it on again plans afresh from the next step; activate and reset turn it "
    "off. Works in any run state.",
)
async def put_random_events(
    request: RandomEventsRequest, context: AdapterContext = Depends(get_context)
) -> RandomEventsReport:
    return await context.scenarios.set_random_events(request)
