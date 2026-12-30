"""The site as it really behaves for one slot: batteries deliver what their power and state of
charge allow, and PV is curtailed only when export would break the export limit. The closed loop
(`receding_horizon.py`) applies each schedule's setpoints through here against the actual load
and PV, not the forecast."""

from collections.abc import Sequence
from dataclasses import dataclass

from optimizer.constants.scheduling import SCHEDULING_SLOT_HOURS
from optimizer.scheduling.settle import soc_after
from optimizer.schemas.scheduling import BatteryUnit, SiteLimits


def deliverable_kw(battery: BatteryUnit, soc_kwh: float, requested_kw: float) -> float:
    """The setpoint clamped to the power rating and to the energy left (discharge) or the room
    left (charge) within one slot."""
    if requested_kw >= 0:
        available_kw = max(soc_kwh - battery.min_kwh, 0.0) * battery.discharge_efficiency
        return min(requested_kw, battery.power_kw, available_kw / SCHEDULING_SLOT_HOURS)
    room_kw = max(battery.max_kwh - soc_kwh, 0.0) / battery.charge_efficiency
    return -min(-requested_kw, battery.power_kw, room_kw / SCHEDULING_SLOT_HOURS)


@dataclass(frozen=True)
class SlotOutcome:
    battery_kw: tuple[float, ...]  # delivered, + discharge / - charge
    soc_kwh: tuple[float, ...]  # at the end of the slot
    pv_curtailed_kw: float


def apply_slot(
    batteries: Sequence[BatteryUnit],
    soc_kwh: Sequence[float],
    requested_kw: Sequence[float],
    load_kw: float,
    pv_kw: float,
    limits: SiteLimits,
) -> SlotOutcome:
    delivered = [
        deliverable_kw(battery, soc, request)
        for battery, soc, request in zip(batteries, soc_kwh, requested_kw, strict=True)
    ]
    export_kw = pv_kw + sum(delivered) - load_kw
    curtailed = 0.0
    if limits.export_limit_kw is not None and export_kw > limits.export_limit_kw:
        curtailed = min(export_kw - limits.export_limit_kw, pv_kw)
    return SlotOutcome(
        battery_kw=tuple(delivered),
        soc_kwh=tuple(
            soc_after(battery, soc, kw)
            for battery, soc, kw in zip(batteries, soc_kwh, delivered, strict=True)
        ),
        pv_curtailed_kw=curtailed,
    )
