"""Fixed values of the Modbus protocol and the poller (settings per environment are in config.py)."""

# Modbus Application Protocol spec: the most registers one read request (PDU) may ask for.
MODBUS_MAX_REGISTERS_PER_READ = 125

# Scan ranges (helpers/device_points/scan_range_computation.py): a gap wider than this many
# registers between two points starts a new range instead of reading the unused registers.
MODBUS_SCAN_RANGE_MAX_REGISTER_GAP = 10

# A scan range the poll cycle had no time left for (services/modbus/session.py): stored as a failed
# read with this status code and message.
MODBUS_POLL_DEADLINE_MISSED_STATUS = 504
MODBUS_POLL_DEADLINE_MISSED_MESSAGE = "Not read: the poll cycle's deadline was reached"
