"""The load profile a study sizes against: net grid import in kW as 15-minute means, on a
continuous slot grid (gaps filled by linear interpolation and counted)."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from optimizer.constants.sizing import SIZING_SLOT

_KW_FACTORS = {"w": 0.001, "kw": 1.0, "mw": 1000.0}


@dataclass(frozen=True)
class Profile:
    start: datetime  # UTC, on a slot boundary: the start of values[0]
    values_kw: list[float]  # one per slot, gaps filled
    missing_slots: int  # slots that had no reading (filled)

    def slot_start(self, index: int) -> datetime:
        return self.start + SIZING_SLOT * index


def kw_factor(unit: str | None) -> float | None:
    """Multiply a reading in this unit to get kW; None for a unit that isn't power."""
    return _KW_FACTORS.get((unit or "").strip().lower())


def floor_to_slot(moment: datetime) -> datetime:
    moment = moment.astimezone(UTC)
    epoch = datetime(1970, 1, 1, tzinfo=UTC)
    slots = (moment - epoch) // SIZING_SLOT
    return epoch + SIZING_SLOT * slots


def slot_means(samples: Iterable[tuple[datetime, float]]) -> dict[datetime, float]:
    """The mean of the samples in each 15-minute slot (UTC slot start -> kW)."""
    sums: defaultdict[datetime, float] = defaultdict(float)
    counts: defaultdict[datetime, int] = defaultdict(int)
    for moment, value in samples:
        slot = floor_to_slot(moment)
        sums[slot] += value
        counts[slot] += 1
    return {slot: sums[slot] / counts[slot] for slot in sums}


def sum_components(components: list[dict[datetime, float]]) -> dict[datetime, float]:
    """Add the components slot by slot; a slot counts only where every component has a value."""
    if not components:
        return {}
    shared = set(components[0]).intersection(*components[1:])
    return {slot: sum(component[slot] for component in components) for slot in shared}


def build_profile(
    slot_values: dict[datetime, float], start: datetime | None = None, end: datetime | None = None
) -> Profile | None:
    """A continuous slot grid over [start, end) (default: the first to the last slot with a
    value). Interior gaps are interpolated linearly, edge gaps take the nearest value. None when
    no slot in the window has a value."""
    first = floor_to_slot(start) if start is not None else None
    if slot_values:
        first = first or min(slot_values)
    last_exclusive = (
        floor_to_slot(end - timedelta(microseconds=1)) + SIZING_SLOT
        if end is not None
        else (max(slot_values) + SIZING_SLOT if slot_values else None)
    )
    if first is None or last_exclusive is None or last_exclusive <= first:
        return None
    count = (last_exclusive - first) // SIZING_SLOT
    raw: list[float | None] = [
        slot_values.get(first + SIZING_SLOT * index) for index in range(count)
    ]
    known = [index for index, value in enumerate(raw) if value is not None]
    if not known:
        return None
    filled = _interpolate(raw, known)
    return Profile(start=first, values_kw=filled, missing_slots=count - len(known))


def _interpolate(raw: list[float | None], known: list[int]) -> list[float]:
    values = [0.0] * len(raw)
    first_known, last_known = known[0], known[-1]
    for index in range(len(raw)):
        if index <= first_known:
            values[index] = raw[first_known] or 0.0
        elif index >= last_known:
            values[index] = raw[last_known] or 0.0
    for left, right in zip(known, known[1:], strict=False):
        left_value = raw[left] or 0.0
        right_value = raw[right] or 0.0
        span = right - left
        for index in range(left, right + 1):
            values[index] = left_value + (right_value - left_value) * (index - left) / span
    return values
