"""Read one device and turn its registers into a batch of point values (as backend-ot's poller does).

Not reported: points with record_enabled false. Not queued at all: a batch whose every value is
unreadable (backend-ot's poller skips storing a complete poll failure the same way).
"""

import logging
from datetime import UTC, datetime

from edge_collector.decode import decode_point
from edge_collector.modbus_reader import RegisterReader, read_device_registers
from edge_collector.schemas.backend_ot import EdgeDeviceBatch, EdgePointValue, EdgePollDevice

logger = logging.getLogger(__name__)


def _as_number(value: float | bool | None) -> float | None:
    return None if value is None else float(value)


async def poll_device(reader: RegisterReader, device: EdgePollDevice) -> EdgeDeviceBatch | None:
    """The device's batch, stamped with the time it was read; None when there is nothing to store."""
    recorded = [point for point in device.points if point.record_enabled]
    if not recorded:
        return None
    timestamp = datetime.now(UTC)
    register_map = await read_device_registers(reader, device)
    readings = [
        EdgePointValue(device_point_id=point.device_point_id, value=_as_number(decode_point(point, register_map)))
        for point in recorded
    ]
    if all(reading.value is None for reading in readings):
        logger.warning("device=%s: every point unreadable, nothing queued", device.name)
        return None
    return EdgeDeviceBatch(device_id=device.device_id, timestamp=timestamp, readings=readings)
