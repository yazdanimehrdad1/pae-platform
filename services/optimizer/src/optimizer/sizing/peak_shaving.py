"""Rule-based peak-shaving dispatch.

For each billing month the battery holds grid import at a target: it discharges whatever the
load is above the target and recharges (from the grid or from PV export) up to the target when
the load is below it. The target is the lowest one the battery can hold for the whole month,
found by bisection with perfect knowledge of that month's load: an upper bound on what a real
controller achieves. The state of charge carries over from one month to the next.
"""

from dataclasses import dataclass, field
from datetime import datetime, tzinfo

from optimizer.constants.sizing import (
    SIZING_PEAK_TARGET_SEARCH_STEPS,
    SIZING_PEAK_TARGET_TOLERANCE_KW,
    SIZING_SLOT,
    SIZING_SLOT_HOURS,
)


@dataclass(frozen=True)
class BatterySpec:
    power_kw: float
    energy_kwh: float
    min_soc_fraction: float
    max_soc_fraction: float
    round_trip_efficiency: float

    @property
    def min_kwh(self) -> float:
        return self.energy_kwh * self.min_soc_fraction

    @property
    def max_kwh(self) -> float:
        return self.energy_kwh * self.max_soc_fraction

    @property
    def one_way_efficiency(self) -> float:
        return self.round_trip_efficiency**0.5


@dataclass(frozen=True)
class MonthSlice:
    label: str  # YYYY-MM in the billing time zone
    first: int  # first slot index
    end: int  # one past the last slot index
    days_in_month: float


@dataclass
class Dispatch:
    grid_kw: list[float] = field(default_factory=list[float])
    battery_kw: list[float] = field(default_factory=list[float])  # + discharge, - charge
    soc_kwh: list[float] = field(default_factory=list[float])  # at the end of each slot
    month_targets_kw: list[float] = field(default_factory=list[float])


def month_slices(start: datetime, slot_count: int, zone: tzinfo) -> list[MonthSlice]:
    """Split the slot grid into billing months (calendar months in the given zone)."""
    slices: list[MonthSlice] = []
    current_label = ""
    first = 0
    for index in range(slot_count):
        local = (start + SIZING_SLOT * index).astimezone(zone)
        label = f"{local.year:04d}-{local.month:02d}"
        if label != current_label:
            if current_label:
                slices.append(_month(current_label, first, index))
            current_label, first = label, index
    if current_label:
        slices.append(_month(current_label, first, slot_count))
    return slices


def _month(label: str, first: int, end: int) -> MonthSlice:
    year, month = (int(part) for part in label.split("-"))
    next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
    days = (datetime(next_year, next_month, 1) - datetime(year, month, 1)).days
    return MonthSlice(label=label, first=first, end=end, days_in_month=float(days))


def _step(
    load_kw: float, target_kw: float, soc_kwh: float, spec: BatterySpec
) -> tuple[float, float]:
    """One slot at a target: (battery kW, + discharge / - charge; new state of charge)."""
    efficiency = spec.one_way_efficiency
    if load_kw > target_kw:
        available_kw = (soc_kwh - spec.min_kwh) * efficiency / SIZING_SLOT_HOURS
        discharge_kw = max(0.0, min(load_kw - target_kw, spec.power_kw, available_kw))
        return discharge_kw, soc_kwh - discharge_kw * SIZING_SLOT_HOURS / efficiency
    room_kw = (spec.max_kwh - soc_kwh) / (efficiency * SIZING_SLOT_HOURS)
    charge_kw = max(0.0, min(target_kw - load_kw, spec.power_kw, room_kw))
    return -charge_kw, soc_kwh + charge_kw * SIZING_SLOT_HOURS * efficiency


def _holds(load_kw: list[float], target_kw: float, soc_kwh: float, spec: BatterySpec) -> bool:
    for load in load_kw:
        battery_kw, soc_kwh = _step(load, target_kw, soc_kwh, spec)
        if load - battery_kw > target_kw + SIZING_PEAK_TARGET_TOLERANCE_KW:
            return False
    return True


def lowest_target(load_kw: list[float], soc_kwh: float, spec: BatterySpec) -> float:
    """The lowest import target (kW, >= 0) the battery holds over these slots."""
    peak = max(load_kw)
    if peak <= 0:
        return peak  # never imports: nothing to shave
    low = max(peak - spec.power_kw, 0.0)
    if _holds(load_kw, low, soc_kwh, spec):
        return low
    high = peak  # always held: no discharge is ever needed
    for _ in range(SIZING_PEAK_TARGET_SEARCH_STEPS):
        middle = (low + high) / 2
        if _holds(load_kw, middle, soc_kwh, spec):
            high = middle
        else:
            low = middle
    return high


def dispatch(load_kw: list[float], months: list[MonthSlice], spec: BatterySpec) -> Dispatch:
    """Run the battery over the whole profile, month by month at each month's lowest target.
    Starts full."""
    result = Dispatch()
    soc_kwh = spec.max_kwh
    for month in months:
        month_load = load_kw[month.first : month.end]
        target = lowest_target(month_load, soc_kwh, spec)
        result.month_targets_kw.append(target)
        for load in month_load:
            battery_kw, soc_kwh = _step(load, target, soc_kwh, spec)
            result.grid_kw.append(load - battery_kw)
            result.battery_kw.append(battery_kw)
            result.soc_kwh.append(soc_kwh)
    return result
