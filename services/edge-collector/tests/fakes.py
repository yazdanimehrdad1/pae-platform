"""Test doubles and builders shared by the tests (no network, no Modbus)."""

from edge_collector.modbus_reader import RegisterKind
from edge_collector.schemas.backend_ot import (
    DeviceScanRanges,
    EdgePollDevice,
    EdgePollPlan,
    EdgePollPoint,
    RegisterRange,
)


class FakeReader:
    """Answers reads from a register table per (kind, address); an address in `failing` raises."""

    def __init__(self, registers: dict[tuple[RegisterKind, int], int | bool], failing: set[int] | None = None) -> None:
        self.registers = registers
        self.failing = failing or set()
        self.calls: list[tuple[RegisterKind, int, int]] = []

    async def read(self, device: EdgePollDevice, kind: RegisterKind, address: int, count: int) -> list[int | bool]:
        self.calls.append((kind, address, count))
        if address in self.failing:
            raise ConnectionError("device not answering")
        return [self.registers.get((kind, address + index), 0) for index in range(count)]


def point(point_id: int, address: int, data_type: str = "uint16", size: int = 1, record_enabled: bool = True) -> EdgePollPoint:
    return EdgePollPoint(
        device_point_id=point_id, name=f"p{point_id}", address=address, size=size, data_type=data_type,
        byte_order="big", word_order="msw_first", scale_factor=None, record_enabled=record_enabled,
    )


def device(
    device_id: int = 1,
    points: list[EdgePollPoint] | None = None,
    holding: list[tuple[int, int]] | None = None,
    address_mode: str = "zero_based",
) -> EdgePollDevice:
    return EdgePollDevice(
        device_id=device_id, name=f"device-{device_id}", host="192.168.1.10", port=502, server_address=1,
        modbus_address_mode=address_mode,
        scan_ranges=DeviceScanRanges(holding=[RegisterRange(start_index=s, count=c) for s, c in (holding or [(0, 10)])]),
        points=points if points is not None else [point(11, 0), point(12, 1)],
    )


def plan(fingerprint: str = "2@t1", devices: list[EdgePollDevice] | None = None) -> EdgePollPlan:
    return EdgePollPlan(site_id=1002, fingerprint=fingerprint, devices=devices if devices is not None else [device()])
