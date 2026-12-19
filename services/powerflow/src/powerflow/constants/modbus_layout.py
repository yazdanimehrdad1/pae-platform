"""The Modbus register layout's device slots (see point_standard/layout.py)."""

# Device slots in one Modbus group: a group is 1000 registers and a device owns 100 of them.
MODBUS_LAYOUT_SLOTS_PER_GROUP = 10
# The first slot a BESS, PV or load may take in its group.
MODBUS_LAYOUT_ASSET_FIRST_SLOT = 0
# The first slot a feeder meter may take: the POI meter always holds slot 0 of the meter group.
MODBUS_LAYOUT_FEEDER_METER_FIRST_SLOT = 1
