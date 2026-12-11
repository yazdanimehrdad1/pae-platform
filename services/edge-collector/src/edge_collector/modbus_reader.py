"""Read a device's scan ranges over Modbus TCP into one address -> value map (as backend-ot's poller does).

Each range is read in chunks of at most 125 registers. A range that fails is left out of the map, so
its points decode as unreadable, and the other ranges still count. In one_based mode the request
address is one lower, and the map is keyed by the configured addresses again. How many ranges
failed, and the latest error, are kept for the box's status report.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Literal, Protocol

from pymodbus.client import ModbusTcpClient

from edge_collector.decode import RegisterMap
from edge_collector.schemas.backend_ot import EdgePollDevice

logger = logging.getLogger(__name__)

RegisterKind = Literal["holding", "input", "coils"]
MAX_REGISTERS_PER_READ = 125


class RegisterReader(Protocol):
    """Reads one block; raises on any failure. The real one is ModbusTcpReader; tests pass a fake."""

    async def read(self, device: EdgePollDevice, kind: RegisterKind, address: int, count: int) -> list[int | bool]: ...


@dataclass
class DeviceRead:
    """One read of a device: its registers by configured address, and how its scan ranges went."""

    registers: RegisterMap = field(default_factory=dict)
    ranges: int = 0
    failed_ranges: int = 0
    error: str | None = None


class ModbusReadError(Exception):
    """A Modbus read failed (no connection, timeout, or an exception response)."""


class ModbusTcpReader:
    """pymodbus's blocking client, run off the event loop: one connection per read, as backend-ot does."""

    def __init__(self, default_timeout_seconds: float) -> None:
        self._default_timeout = default_timeout_seconds

    def _read_blocking(self, device: EdgePollDevice, kind: RegisterKind, address: int, count: int) -> list[int | bool]:
        client = ModbusTcpClient(host=device.host, port=device.port, timeout=device.timeout or self._default_timeout)
        try:
            if not client.connect():
                raise ModbusReadError(f"cannot connect to {device.host}:{device.port}")
            if kind == "holding":
                result = client.read_holding_registers(address=address, count=count, device_id=device.server_address)
            elif kind == "input":
                result = client.read_input_registers(address=address, count=count, device_id=device.server_address)
            else:
                result = client.read_coils(address=address, count=count, device_id=device.server_address)
            if result.isError():
                raise ModbusReadError(str(result))
            return list(result.bits) if kind == "coils" else list(result.registers)
        finally:
            client.close()

    async def read(self, device: EdgePollDevice, kind: RegisterKind, address: int, count: int) -> list[int | bool]:
        return await asyncio.to_thread(self._read_blocking, device, kind, address, count)


async def _read_range(
    reader: RegisterReader, device: EdgePollDevice, kind: RegisterKind, start: int, count: int
) -> RegisterMap:
    values: RegisterMap = {}
    offset = 0
    while offset < count:
        chunk_count = min(MAX_REGISTERS_PER_READ, count - offset)
        chunk_start = start + offset
        chunk = await reader.read(device, kind, chunk_start, chunk_count)
        if not chunk:
            return {}
        values.update({chunk_start + index: value for index, value in enumerate(chunk)})
        offset += chunk_count
    return values


async def read_device_registers(reader: RegisterReader, device: EdgePollDevice) -> DeviceRead:
    """All the device's scan ranges as one map keyed by configured address; failed ranges are left out."""
    address_offset = -1 if device.modbus_address_mode == "one_based" else 0
    result = DeviceRead()
    kinds: list[tuple[RegisterKind, list]] = [
        ("holding", device.scan_ranges.holding),
        ("input", device.scan_ranges.input),
        ("coils", device.scan_ranges.coils),
    ]
    for kind, ranges in kinds:
        for register_range in ranges:
            result.ranges += 1
            try:
                raw = await _read_range(
                    reader, device, kind, register_range.start_index + address_offset, register_range.count
                )
            except Exception as error:  # noqa: BLE001 - any failure of one range leaves only it out
                logger.warning(
                    "device=%s %s@%s count=%s failed: %s",
                    device.name, kind, register_range.start_index, register_range.count, error,
                )
                result.failed_ranges += 1
                result.error = f"{kind} {register_range.start_index}+{register_range.count}: {error}"
                continue
            result.registers.update({address - address_offset: value for address, value in raw.items()})
    return result
