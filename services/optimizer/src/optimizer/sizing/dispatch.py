"""Rule-based battery dispatch for sizing, slot by slot, with perfect knowledge of the year.

The site's net load is load minus PV (+ import, - surplus). Each billing month has an import
target (`month_target`). In every slot:
1. net load above the target is discharged away, as far as power and charge allow;
2. with PV ("PV first"), the battery also covers the load from its charge, down to a reserve:
   the energy the import over the target needs in the next 24 hours. It charges from the grid
   only up to that reserve, so the rest of its room is for PV;
3. it charges: PV surplus above the export limit always; other PV surplus only up to a ceiling
   that leaves room for the PV that would go over the export limit later that same day; the
   grid up to the target (without PV: up to that ceiling, with PV: up to the reserve);
4. what is still exported above the export limit is curtailed (wasted PV).
The battery starts full; the state of charge carries over between months. Perfect knowledge
makes this an upper bound on what a real controller achieves.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from optimizer.constants.sizing import (
    SIZING_PEAK_TARGET_SEARCH_STEPS,
    SIZING_PEAK_TARGET_TOLERANCE_KW,
    SIZING_RESERVE_LOOKAHEAD_SLOTS,
    SIZING_SLOT_HOURS,
)
from optimizer.tariffs.bill import BillingMonth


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
    def usable_kwh(self) -> float:
        return self.max_kwh - self.min_kwh

    @property
    def one_way_efficiency(self) -> float:
        return self.round_trip_efficiency**0.5


@dataclass(frozen=True)
class DispatchRule:
    """How the month targets are set and whether PV comes first.
    - import_limit_kw: hold import at or below it (the target never goes above it);
    - shave_peaks: look for the lowest target the battery holds each month (demand charges, or
      no other goal); without it the target is the limit itself;
    - self_consumption: no limit and no demand charge, but PV: the target is 0, so the battery
      covers the load from stored PV surplus and never charges from the grid;
    - pv_first: the site has PV (see the module docstring, step 2).
    """

    import_limit_kw: float | None
    export_limit_kw: float | None
    shave_peaks: bool
    self_consumption: bool
    pv_first: bool = False


@dataclass
class Dispatch:
    grid_kw: list[float] = field(default_factory=list[float])  # + import, - export (curtailed)
    battery_kw: list[float] = field(default_factory=list[float])  # + discharge, - charge
    soc_kwh: list[float] = field(default_factory=list[float])  # at the end of each slot
    curtailed_kw: list[float] = field(default_factory=list[float])  # PV wasted at export limit
    month_targets_kw: list[float] = field(default_factory=list[float])


def export_overflow_kw(net_kw: float, export_limit_kw: float | None) -> float:
    """Surplus above the export limit in a slot with no battery (0 without a limit)."""
    if export_limit_kw is None:
        return 0.0
    return max(0.0, -net_kw - export_limit_kw)


def pv_room_kwh(
    net_kw: Sequence[float], day_ids: Sequence[int], export_limit_kw: float | None
) -> list[float]:
    """For each slot: the PV energy (kWh, grid side) that would go over the export limit later
    the same local day. Charging leaves this much room so the battery can take it."""
    room = [0.0] * len(net_kw)
    running = 0.0
    for index in range(len(net_kw) - 1, -1, -1):
        if index + 1 < len(net_kw) and day_ids[index + 1] != day_ids[index]:
            running = 0.0
        room[index] = running
        running += export_overflow_kw(net_kw[index], export_limit_kw) * SIZING_SLOT_HOURS
    return room


def _ceilings(room_kwh: Sequence[float] | None, count: int, spec: BatterySpec) -> list[float]:
    """The highest charge PV and grid charging may reach in each slot (export room kept)."""
    if room_kwh is None:
        return [spec.max_kwh] * count
    return [
        spec.max_kwh - min(room * spec.one_way_efficiency, spec.usable_kwh) for room in room_kwh
    ]


def _floors(
    net_kw: Sequence[float], target_kw: float, spec: BatterySpec, pv_first: bool
) -> list[float]:
    """The reserve each slot keeps for the import over the target in the next 24 hours (PV
    first only; without PV the battery doesn't discharge below the target, so no reserve)."""
    if not pv_first:
        return [spec.min_kwh] * len(net_kw)
    prefix = [0.0]
    for net in net_kw:
        prefix.append(prefix[-1] + max(0.0, net - target_kw) * SIZING_SLOT_HOURS)
    floors: list[float] = []
    for index in range(len(net_kw)):
        end = min(index + 1 + SIZING_RESERVE_LOOKAHEAD_SLOTS, len(net_kw))
        need_kwh = (prefix[end] - prefix[index + 1]) / spec.one_way_efficiency
        floors.append(spec.min_kwh + min(need_kwh, spec.usable_kwh))
    return floors


def _step(
    net_kw: float,
    target_kw: float,
    soc_kwh: float,
    ceiling_kwh: float,
    floor_kwh: float,
    spec: BatterySpec,
    rule: DispatchRule,
) -> tuple[float, float]:
    """One slot: (battery kW, + discharge / - charge; new state of charge)."""
    efficiency = spec.one_way_efficiency
    slot = SIZING_SLOT_HOURS
    if net_kw > target_kw:
        available_kw = (soc_kwh - spec.min_kwh) * efficiency / slot
        discharge_kw = max(0.0, min(net_kw - target_kw, spec.power_kw, available_kw))
        return discharge_kw, soc_kwh - discharge_kw * slot / efficiency
    if rule.pv_first and net_kw > 0 and soc_kwh > floor_kwh:
        discharge_kw = min(net_kw, spec.power_kw, (soc_kwh - floor_kwh) * efficiency / slot)
        return discharge_kw, soc_kwh - discharge_kw * slot / efficiency

    limit_kw = min(spec.power_kw, max(0.0, (spec.max_kwh - soc_kwh) / (efficiency * slot)))
    # PV that would be curtailed: always worth storing.
    overflow_kw = min(export_overflow_kw(net_kw, rule.export_limit_kw), limit_kw)
    to_ceiling_kw = max(0.0, (ceiling_kwh - soc_kwh) / (efficiency * slot) - overflow_kw)
    other_pv_kw = max(
        0.0, min(max(0.0, -net_kw) - overflow_kw, limit_kw - overflow_kw, to_ceiling_kw)
    )
    grid_level_kwh = floor_kwh if rule.pv_first else ceiling_kwh
    to_level_kw = max(
        0.0, (grid_level_kwh - soc_kwh) / (efficiency * slot) - overflow_kw - other_pv_kw
    )
    from_grid_kw = max(
        0.0,
        min(
            target_kw - net_kw - overflow_kw - other_pv_kw,
            limit_kw - overflow_kw - other_pv_kw,
            to_level_kw,
        ),
    )
    charge_kw = overflow_kw + other_pv_kw + from_grid_kw
    return -charge_kw, soc_kwh + charge_kw * slot * efficiency


def _holds(
    net_kw: Sequence[float],
    ceilings: Sequence[float],
    target_kw: float,
    soc_kwh: float,
    spec: BatterySpec,
    rule: DispatchRule,
) -> bool:
    floors = _floors(net_kw, target_kw, spec, rule.pv_first)
    for net, ceiling, floor in zip(net_kw, ceilings, floors, strict=True):
        battery_kw, soc_kwh = _step(net, target_kw, soc_kwh, ceiling, floor, spec, rule)
        if net - battery_kw > target_kw + SIZING_PEAK_TARGET_TOLERANCE_KW:
            return False
    return True


_SHAVE_ONLY = DispatchRule(None, None, shave_peaks=True, self_consumption=False)


def lowest_target(
    net_kw: Sequence[float],
    soc_kwh: float,
    spec: BatterySpec,
    ceilings: Sequence[float] | None = None,
    rule: DispatchRule = _SHAVE_ONLY,
) -> float:
    """The lowest import target (kW, >= 0) the battery holds over these slots."""
    slot_ceilings = list(ceilings) if ceilings is not None else [spec.max_kwh] * len(net_kw)
    peak = max(net_kw)
    if peak <= 0:
        return peak  # never imports: nothing to shave
    low = max(peak - spec.power_kw, 0.0)
    if _holds(net_kw, slot_ceilings, low, soc_kwh, spec, rule):
        return low
    high = peak  # always held: no discharge is ever needed
    for _ in range(SIZING_PEAK_TARGET_SEARCH_STEPS):
        middle = (low + high) / 2
        if _holds(net_kw, slot_ceilings, middle, soc_kwh, spec, rule):
            high = middle
        else:
            low = middle
    return high


def month_target(
    net_kw: Sequence[float],
    ceilings: Sequence[float],
    soc_kwh: float,
    spec: BatterySpec,
    rule: DispatchRule,
) -> float:
    if rule.self_consumption:
        return 0.0
    if rule.import_limit_kw is not None and not rule.shave_peaks:
        return rule.import_limit_kw
    lowest = lowest_target(net_kw, soc_kwh, spec, ceilings, rule)
    if rule.import_limit_kw is not None:
        # Out of reach: still discharge everything above the limit that it can.
        return min(lowest, rule.import_limit_kw)
    return lowest


def dispatch(
    net_kw: Sequence[float],
    months: list[BillingMonth],
    spec: BatterySpec,
    rule: DispatchRule,
    room_kwh: Sequence[float] | None = None,
) -> Dispatch:
    """Run the battery over the whole profile, month by month at each month's target.
    `room_kwh`: from `pv_room_kwh` (None: no export limit to leave room for)."""
    ceilings = _ceilings(room_kwh, len(net_kw), spec)
    result = Dispatch()
    soc_kwh = spec.max_kwh
    for month in months:
        month_net = net_kw[month.first : month.end]
        month_ceilings = ceilings[month.first : month.end]
        target = month_target(month_net, month_ceilings, soc_kwh, spec, rule)
        result.month_targets_kw.append(target)
        floors = (
            [spec.min_kwh] * len(month_net)
            if rule.self_consumption
            else _floors(month_net, target, spec, rule.pv_first)
        )
        for net, ceiling, floor in zip(month_net, month_ceilings, floors, strict=True):
            battery_kw, soc_kwh = _step(net, target, soc_kwh, ceiling, floor, spec, rule)
            grid = net - battery_kw
            curtailed = export_overflow_kw(grid, rule.export_limit_kw)
            result.grid_kw.append(grid + curtailed)
            result.curtailed_kw.append(curtailed)
            result.battery_kw.append(battery_kw)
            result.soc_kwh.append(soc_kwh)
    return result


def without_battery(net_kw: Sequence[float], export_limit_kw: float | None) -> Dispatch:
    """The site with no battery: the net load, with export above the limit curtailed."""
    result = Dispatch()
    for net in net_kw:
        curtailed = export_overflow_kw(net, export_limit_kw)
        result.grid_kw.append(net + curtailed)
        result.curtailed_kw.append(curtailed)
        result.battery_kw.append(0.0)
        result.soc_kwh.append(0.0)
    return result
