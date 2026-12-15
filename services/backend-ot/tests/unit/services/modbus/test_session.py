"""Unit tests for reading a lane over one session (services.modbus.session).

Invariants guarded: a lane opens exactly one session and always closes it; a refused connection
fails every device of the lane without trying anything more; a failed read fails only its own
chunk and the lane goes on; a lost connection is opened again once, and if that fails the rest of
the lane fails without more attempts; no read starts unless it can time out before the cycle's
deadline; registers are keyed by the address the points name, not the one sent on the wire.
The Modbus thread pool is sized by MODBUS_POLL_WORKERS and created afresh after a shutdown.
"""

from collections.abc import Iterator

import pytest
from pydantic import BaseModel
from pymodbus.exceptions import ModbusIOException

from config import settings
from schemas.internal_models import (
    DeviceRead,
    EndpointLane,
    FailedScanRange,
    ModbusEndpoint,
    PollKind,
    RegisterChunk,
)
from services.modbus.session import get_modbus_executor, run_lane, shutdown_modbus_executor

ENDPOINT = ModbusEndpoint(host="192.168.168.201", port=502)
TIMEOUT_S = 2.0
FAR_DEADLINE = 1_000.0


class Read(BaseModel):
    kind: PollKind
    address: int
    count: int
    unit_id: int


class FakeSession:
    """Stands in for ModbusSession: scripted connects and reads, a clock that moves per read."""

    def __init__(
        self,
        connects: list[bool] | None = None,
        failing_addresses: frozenset[int] = frozenset(),
        dropping_addresses: frozenset[int] = frozenset(),
        clock: "FakeClock | None" = None,
    ) -> None:
        self.connect_results = list(connects or [True])
        self.failing_addresses = failing_addresses
        self.dropping_addresses = dropping_addresses
        self.clock = clock
        self.reads: list[Read] = []
        self.connect_calls = 0
        self.closed = False
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected

    def connect(self) -> bool:
        self.connect_calls += 1
        self._connected = self.connect_results.pop(0) if self.connect_results else True
        return self._connected

    def read(self, kind: PollKind, address: int, count: int, unit_id: int) -> list[int | bool]:
        self.reads.append(Read(kind=kind, address=address, count=count, unit_id=unit_id))
        if self.clock is not None:
            self.clock.now += 1.0
        if address in self.dropping_addresses:
            self._connected = False
            raise ModbusIOException("connection reset")
        if address in self.failing_addresses:
            raise ModbusIOException("no response")
        return [address * 100 + offset for offset in range(count)]

    def close(self) -> None:
        self.closed = True


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def chunk(start_index: int, count: int = 2, request_address: int | None = None) -> RegisterChunk:
    return RegisterChunk(
        poll_kind="holding",
        start_index=start_index,
        count=count,
        request_address=start_index if request_address is None else request_address,
    )


def device_read(device_id: int, chunks: list[RegisterChunk], unit_id: int = 1) -> DeviceRead:
    return DeviceRead(
        site_id=1,
        site_name="RICU",
        device_id=device_id,
        device_name=f"device-{device_id}",
        unit_id=unit_id,
        chunks=chunks,
        points=[],
    )


def lane(*devices: DeviceRead) -> EndpointLane:
    return EndpointLane(endpoint=ENDPOINT, timeout_s=TIMEOUT_S, devices=list(devices))


def run(
    test_lane: EndpointLane,
    session: FakeSession,
    cycle_end: float = FAR_DEADLINE,
    clock: FakeClock | None = None,
):
    opened: list[tuple[ModbusEndpoint, float]] = []

    def open_session(endpoint: ModbusEndpoint, timeout_s: float) -> FakeSession:
        opened.append((endpoint, timeout_s))
        return session

    result = run_lane(test_lane, cycle_end, open_session=open_session, clock=clock or FakeClock())
    assert opened == [(ENDPOINT, TIMEOUT_S)], "a lane opens exactly one session"
    assert session.closed, "the session is always closed"
    return result


class TestAHealthyLane:
    def test_every_chunk_is_read_in_order_over_one_session_with_each_devices_unit_id(self):
        session = FakeSession()

        result = run(
            lane(
                device_read(1, [chunk(10), chunk(20)], unit_id=3),
                device_read(2, [chunk(30)], unit_id=4),
            ),
            session,
        )

        assert result.connected
        assert [(read.address, read.unit_id) for read in session.reads] == [
            (10, 3),
            (20, 3),
            (30, 4),
        ]
        assert session.connect_calls == 1
        assert result.devices[0].register_map.values == {10: 1000, 11: 1001, 20: 2000, 21: 2001}
        assert result.devices[0].failed_ranges == []
        assert not result.devices[0].had_read_error

    def test_registers_are_keyed_by_the_points_address_not_the_wire_address(self):
        session = FakeSession()

        result = run(lane(device_read(1, [chunk(1, count=1, request_address=0)])), session)

        assert session.reads[0].address == 0
        assert result.devices[0].register_map.values == {1: 0}


class TestARefusedConnection:
    def test_every_device_fails_and_nothing_is_read(self):
        session = FakeSession(connects=[False])

        result = run(
            lane(device_read(1, [chunk(10), chunk(20)]), device_read(2, [chunk(30)])), session
        )

        assert not result.connected
        assert session.reads == []
        assert session.connect_calls == 1
        assert [len(device.failed_ranges) for device in result.devices] == [2, 1]
        assert {
            failed.status_code for device in result.devices for failed in device.failed_ranges
        } == {503}
        assert "192.168.168.201:502" in result.devices[0].failed_ranges[0].error_message
        assert not any(device.had_read_error for device in result.devices)


class TestAFailedRead:
    def test_only_that_chunk_fails_and_the_lane_goes_on(self):
        session = FakeSession(failing_addresses=frozenset({20}))

        result = run(
            lane(device_read(1, [chunk(10), chunk(20)]), device_read(2, [chunk(30)])), session
        )

        first, second = result.devices
        assert first.register_map.values == {10: 1000, 11: 1001}
        assert [(failed.start_index, failed.count) for failed in first.failed_ranges] == [(20, 2)]
        assert first.had_read_error
        assert second.register_map.values == {30: 3000, 31: 3001}
        assert not second.had_read_error


class TestALostConnection:
    def test_it_is_opened_again_and_the_lane_goes_on(self):
        session = FakeSession(connects=[True, True], dropping_addresses=frozenset({10}))

        result = run(lane(device_read(1, [chunk(10)]), device_read(2, [chunk(30)])), session)

        assert session.connect_calls == 2
        assert result.devices[1].register_map.values == {30: 3000, 31: 3001}

    def test_if_it_cannot_be_opened_again_the_rest_of_the_lane_fails_without_more_attempts(self):
        session = FakeSession(connects=[True, False], dropping_addresses=frozenset({10}))

        result = run(
            lane(device_read(1, [chunk(10), chunk(20)]), device_read(2, [chunk(30)])), session
        )

        assert [read.address for read in session.reads] == [10]
        assert session.connect_calls == 2
        assert result.connected
        assert [failed.start_index for failed in result.devices[0].failed_ranges] == [10, 20]
        assert result.devices[0].failed_ranges[1].status_code == 503
        assert [failed.start_index for failed in result.devices[1].failed_ranges] == [30]


class TestTheDeadline:
    def test_no_read_starts_unless_it_can_time_out_before_the_deadline(self):
        clock = FakeClock()
        session = FakeSession(clock=clock)
        # Each read takes 1 s; a read may start only while now + 2 s (the timeout) <= 2.5 s.
        result = run(
            lane(device_read(1, [chunk(10), chunk(20)]), device_read(2, [chunk(30)])),
            session,
            cycle_end=2.5,
            clock=clock,
        )

        assert [read.address for read in session.reads] == [10]
        assert result.devices[0].failed_ranges == [
            FailedScanRange(
                poll_kind="holding",
                start_index=20,
                count=2,
                status_code=504,
                error_message="Not read: the poll cycle's deadline was reached",
            )
        ]
        assert [failed.status_code for failed in result.devices[1].failed_ranges] == [504]
        assert not result.devices[1].had_read_error


@pytest.fixture
def fresh_modbus_executor() -> Iterator[None]:
    shutdown_modbus_executor()
    yield
    shutdown_modbus_executor()


@pytest.mark.usefixtures("fresh_modbus_executor")
class TestModbusThreadPool:
    def test_the_pool_is_sized_by_the_setting(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "modbus_poll_workers", 3)

        assert get_modbus_executor()._max_workers == 3

    def test_the_pool_is_created_once_and_reused(self):
        assert get_modbus_executor() is get_modbus_executor()

    def test_after_a_shutdown_the_next_call_creates_a_fresh_pool(self):
        first = get_modbus_executor()

        shutdown_modbus_executor()

        assert get_modbus_executor() is not first
