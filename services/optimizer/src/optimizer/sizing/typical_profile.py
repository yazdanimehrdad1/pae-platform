"""A year of estimated load from a typical shape: the load type's hourly weekday/weekend shape
and monthly season factor, with seeded variation, scaled to the user's min and max kW. Built in
the study's time zone (shapes are local wall time). Pure and deterministic."""

import math
import random
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from optimizer.constants.sizing import SIZING_SLOT
from optimizer.constants.typical_profiles import (
    TYPICAL_PROFILE_DAY_VARIATION,
    TYPICAL_PROFILE_FIRST_WEEKEND_DAY,
    TYPICAL_PROFILE_SEASON,
    TYPICAL_PROFILE_SLOT_VARIATION,
    TYPICAL_PROFILE_WEEKDAY,
    TYPICAL_PROFILE_WEEKEND,
    TypicalLoadType,
)
from optimizer.sizing.profile import Profile

_SLOT_MIDDLE_HOURS = SIZING_SLOT.total_seconds() / 3600 / 2


def _hourly_value(shape: tuple[float, ...], hours: float) -> float:
    """The shape at a time of day: each value sits at the middle of its hour, linear between."""
    position = hours - 0.5
    below = math.floor(position)
    fraction = position - below
    first = shape[below % 24]
    second = shape[(below + 1) % 24]
    return first + (second - first) * fraction


def typical_profile(
    load_type: TypicalLoadType, min_kw: float, max_kw: float, year: int, timezone: str
) -> Profile:
    """Every 15-minute slot of `year` in `timezone`: the lowest is min_kw, the highest max_kw."""
    zone = ZoneInfo(timezone)
    start = datetime(year, 1, 1, tzinfo=zone).astimezone(UTC)
    end = datetime(year + 1, 1, 1, tzinfo=zone).astimezone(UTC)
    count = (end - start) // SIZING_SLOT
    weekday_shape = TYPICAL_PROFILE_WEEKDAY[load_type]
    weekend_shape = TYPICAL_PROFILE_WEEKEND[load_type]
    season = TYPICAL_PROFILE_SEASON[load_type]
    generator = random.Random(f"{load_type}-{year}")

    raw: list[float] = []
    day_factors: dict[tuple[int, int], float] = {}
    for index in range(count):
        local = (start + SIZING_SLOT * index).astimezone(zone)
        day_key = (local.month, local.day)
        if day_key not in day_factors:
            day_factors[day_key] = 1 + generator.uniform(
                -TYPICAL_PROFILE_DAY_VARIATION, TYPICAL_PROFILE_DAY_VARIATION
            )
        shape = (
            weekend_shape if local.weekday() >= TYPICAL_PROFILE_FIRST_WEEKEND_DAY else weekday_shape
        )
        hours = local.hour + local.minute / 60 + _SLOT_MIDDLE_HOURS
        slot_factor = 1 + generator.uniform(
            -TYPICAL_PROFILE_SLOT_VARIATION, TYPICAL_PROFILE_SLOT_VARIATION
        )
        raw.append(
            _hourly_value(shape, hours)
            * season[local.month - 1]
            * day_factors[day_key]
            * slot_factor
        )

    lowest, highest = min(raw), max(raw)
    span = highest - lowest
    values = [min_kw + (max_kw - min_kw) * (value - lowest) / span for value in raw]
    return Profile(start=start, values_kw=values, missing_slots=0)
