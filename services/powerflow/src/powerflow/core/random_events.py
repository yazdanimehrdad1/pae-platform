"""Random events: the engine starts the active site's event scenarios at random times, a few per
simulated day, so a run sees faults, trips and grid events without anyone scheduling them.

Each sim day (86 400 s of sim time from when random events were turned on) gets its own plan:
`events_per_day` distinct steps drawn uniformly within the day, each with a scenario drawn from
the chosen ones. The draws are seeded by (site seed, day number), so a run is reproducible. When a
planned scenario is still scheduled or playing at its time, that event is skipped (counted).
"""

import zlib
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

SECONDS_PER_DAY = 86_400
MAX_EVENTS_PER_DAY = 24
RANDOM_EVENTS_STREAM = zlib.crc32(b"random-events")


class RandomEventsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    events_per_day: int = Field(default=3, ge=1, le=MAX_EVENTS_PER_DAY)
    scenarios: list[str] | None = Field(
        default=None,
        description="Draw from these event scenarios of the active site; null = every valid one.",
    )


class PlannedEvent(BaseModel):
    scenario: str
    step: int = Field(description="The engine step it starts at (its step 1).")
    sim_time: datetime


class RandomEventsReport(BaseModel):
    enabled: bool
    events_per_day: int | None
    scenarios: list[str] = Field(description="The scenarios drawn from.")
    upcoming: list[PlannedEvent] = Field(description="Planned for the current sim day, in order.")
    started: int = Field(description="Events started since random events were turned on.")
    skipped: int = Field(description="Events skipped: their scenario was still running.")


@dataclass(frozen=True)
class PlannedStart:
    scenario: str
    step: int


def steps_per_day(step_s: float) -> int:
    return max(1, round(SECONDS_PER_DAY / step_s))


def plan_day(
    scenarios: list[str], events_per_day: int, first_step: int, day_steps: int, seed: int, day: int
) -> list[PlannedStart]:
    """`events_per_day` starts at distinct random steps in [first_step, first_step + day_steps),
    in step order, each with a random scenario. Seeded by (seed, day)."""
    if not scenarios:
        return []
    rng = np.random.default_rng((seed, day, RANDOM_EVENTS_STREAM))
    count = min(events_per_day, day_steps)
    offsets = np.sort(rng.choice(day_steps, size=count, replace=False))
    picks = rng.integers(0, len(scenarios), size=count)
    return [
        PlannedStart(scenarios[int(pick)], first_step + int(offset))
        for offset, pick in zip(offsets, picks, strict=True)
    ]
