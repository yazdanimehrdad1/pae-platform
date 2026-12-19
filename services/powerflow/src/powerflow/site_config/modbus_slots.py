"""Each BESS, PV, load and feeder meter's Modbus slot: its 100-register block in its group.

A stored site carries every slot (SiteLibrary writes them with `with_modbus_slots` before
storing), so removing or reordering assets never moves another device. A config without slots
(an API client that left them out, or a copy made without validation) gets the lowest free slot
for each asset, in list order: for a site that never had slots, that is the old position-based
layout, so its addresses don't change.
"""

from collections.abc import Sequence

from powerflow.constants.modbus_layout import (
    MODBUS_LAYOUT_ASSET_FIRST_SLOT,
    MODBUS_LAYOUT_FEEDER_METER_FIRST_SLOT,
    MODBUS_LAYOUT_SLOTS_PER_GROUP,
)
from powerflow.site_config.models import ModbusSlotted, SiteConfig


def resolve_slots(members: Sequence[ModbusSlotted], first_slot: int) -> dict[str, int]:
    """id → slot: the stored slot, else the lowest free one (in list order). SiteConfig's
    validation has already checked that every member fits and no slot is taken twice."""
    taken = {member.modbus_slot for member in members if member.modbus_slot is not None}
    free = (slot for slot in range(first_slot, MODBUS_LAYOUT_SLOTS_PER_GROUP) if slot not in taken)
    return {
        member.id: member.modbus_slot if member.modbus_slot is not None else next(free)
        for member in members
    }


def bess_slots(config: SiteConfig) -> dict[str, int]:
    return resolve_slots(config.bess, MODBUS_LAYOUT_ASSET_FIRST_SLOT)


def pv_slots(config: SiteConfig) -> dict[str, int]:
    return resolve_slots(config.pv, MODBUS_LAYOUT_ASSET_FIRST_SLOT)


def load_slots(config: SiteConfig) -> dict[str, int]:
    return resolve_slots(config.loads, MODBUS_LAYOUT_ASSET_FIRST_SLOT)


def feeder_meter_slots(config: SiteConfig) -> dict[str, int]:
    return resolve_slots(config.meters, MODBUS_LAYOUT_FEEDER_METER_FIRST_SLOT)


def with_modbus_slots(config: SiteConfig) -> SiteConfig:
    """The config with every slot written in (the resolved ones), ready to store."""
    bess = bess_slots(config)
    pv = pv_slots(config)
    loads = load_slots(config)
    meters = feeder_meter_slots(config)
    return config.model_copy(
        update={
            "bess": [
                item.model_copy(update={"modbus_slot": bess[item.id]}) for item in config.bess
            ],
            "pv": [item.model_copy(update={"modbus_slot": pv[item.id]}) for item in config.pv],
            "loads": [
                item.model_copy(update={"modbus_slot": loads[item.id]}) for item in config.loads
            ],
            "meters": [
                item.model_copy(update={"modbus_slot": meters[item.id]}) for item in config.meters
            ],
        }
    )
