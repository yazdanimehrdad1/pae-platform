"""The similar-day load profile: each 15-minute slot of a coming day is the mean of the same
slot on the most recent past days of the same type (weekday or weekend, in the site's timezone).
Pure functions: no I/O, no clock."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from intelli_gateway.schemas.load_forecast import LoadInterval, LoadSample
from intelli_gateway.utils.time_slots import SLOT

SLOTS_PER_DAY = 96


@dataclass(frozen=True)
class ProfileSettings:
    weekday_days: int = 10  # past weekdays averaged for a weekday
    weekend_days: int = 4  # past weekend days averaged for a weekend day
    min_coverage: float = 0.9  # a past day counts only with this share of its slots measured


def is_weekend(day: date) -> bool:
    # Holidays: treat as weekend (not yet).
    return day.weekday() >= 5


def slot_of(local: datetime) -> int:
    """The 15-minute slot of the local day (0..95)."""
    return (local.hour * 60 + local.minute) // 15


def build_profile(
    history: Sequence[LoadSample],
    start: datetime,
    end: datetime,
    timezone: ZoneInfo,
    settings: ProfileSettings,
) -> list[LoadInterval]:
    """Forecast intervals over [start, end) (start on a 15-minute boundary). Only whole past
    days before start's local day are used. A slot no chosen day measured is left out."""
    days: defaultdict[date, dict[int, float]] = defaultdict(dict)
    for sample in history:
        local = sample.interval_start.astimezone(timezone)
        days[local.date()][slot_of(local)] = sample.load_kw

    today = start.astimezone(timezone).date()
    needed = settings.min_coverage * SLOTS_PER_DAY
    complete = sorted(
        (day for day, slots in days.items() if day < today and len(slots) >= needed),
        reverse=True,
    )
    weekdays = [day for day in complete if not is_weekend(day)][: settings.weekday_days]
    weekends = [day for day in complete if is_weekend(day)][: settings.weekend_days]
    # Too little history for one type: borrow the other, so a new site still gets a forecast.
    chosen = {False: weekdays or weekends, True: weekends or weekdays}

    intervals: list[LoadInterval] = []
    moment = start
    while moment < end:
        local = moment.astimezone(timezone)
        slot = slot_of(local)
        values = [days[day][slot] for day in chosen[is_weekend(local.date())] if slot in days[day]]
        if values:
            # Option 3: scale by forecast vs. history temperature here.
            intervals.append(
                LoadInterval(
                    interval_start=moment,
                    interval_end=moment + SLOT,
                    load_kw=sum(values) / len(values),
                    days_used=len(values),
                )
            )
        moment += SLOT
    return intervals
