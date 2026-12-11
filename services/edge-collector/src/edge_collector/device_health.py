"""How the box last read each device, for its status report to the cloud (kept in memory only).

ok = every scan range read; partial = some failed; failing = none read. last_ok_at is the last
complete read since the box started; after a restart the report starts fresh.
"""

from datetime import datetime

from edge_collector.modbus_reader import DeviceRead
from edge_collector.schemas.backend_ot import EdgeDeviceReadState, EdgeDeviceStatus, EdgePollPlan

MAX_ERROR_LENGTH = 500


def read_state(read: DeviceRead) -> EdgeDeviceReadState:
    if read.failed_ranges == 0:
        return "ok"
    return "failing" if read.failed_ranges >= read.ranges else "partial"


class DeviceHealth:
    def __init__(self) -> None:
        self._statuses: dict[int, EdgeDeviceStatus] = {}

    def record(self, device_id: int, checked_at: datetime, read: DeviceRead) -> None:
        state = read_state(read)
        previous = self._statuses.get(device_id)
        last_ok_at = checked_at if state == "ok" else (previous.last_ok_at if previous is not None else None)
        error = None if state == "ok" else (read.error or "read failed")[:MAX_ERROR_LENGTH]
        self._statuses[device_id] = EdgeDeviceStatus(
            device_id=device_id, state=state, checked_at=checked_at, last_ok_at=last_ok_at, error=error
        )

    def report(self, plan: EdgePollPlan) -> list[EdgeDeviceStatus]:
        """The devices of this plan that were read, in plan order."""
        return [self._statuses[device.device_id] for device in plan.devices if device.device_id in self._statuses]
