"""Read one device and turn its registers into a batch of point values (as backend-ot's poller does).

Not reported: points with record_enabled false. Not queued at all: a batch whose every value is
unreadable (backend-ot's poller skips storing a complete poll failure the same way).
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from edge_collector.decode import decode_point
from edge_collector.modbus_reader import DeviceRead, RegisterReader, read_device_registers
from edge_collector.schemas.backend_ot import EdgeDeviceBatch, EdgePointValue, EdgePollDevice

logger = logging.getLogger(__name__)


def _as_number(value: float | bool | None) -> float | None:
    return None if value is None else float(value)


@dataclass
class DevicePoll:
    """One poll of a device: the batch to queue (None = nothing to store) and how the read went
    (None = not read at all: it has no recorded points)."""

    device_id: int
    checked_at: datetime
    batch: EdgeDeviceBatch | None
    read: DeviceRead | None


async def poll_device(reader: RegisterReader, device: EdgePollDevice) -> DevicePoll:
    """Read the device; its batch is stamped with the time it was read."""
    timestamp = datetime.now(UTC)
    recorded = [point for point in device.points if point.record_enabled]
    if not recorded:
        return DevicePoll(device_id=device.device_id, checked_at=timestamp, batch=None, read=None)
    read = await read_device_registers(reader, device)
    readings = [
        EdgePointValue(device_point_id=point.device_point_id, value=_as_number(decode_point(point, read.registers)))
        for point in recorded
    ]
    batch: EdgeDeviceBatch | None = EdgeDeviceBatch(device_id=device.device_id, timestamp=timestamp, readings=readings)
    if all(reading.value is None for reading in readings):
        logger.warning("device=%s: every point unreadable, nothing queued", device.name)
        batch = None
    return DevicePoll(device_id=device.device_id, checked_at=timestamp, batch=batch, read=read)
