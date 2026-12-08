"""Unit tests for the Modbus poller (helpers.modbus.poll_device, helpers.modbus.modbus_data_mapping).

Reading registers: reads run on the Modbus thread pool, never on the event loop, so a slow or
dead device can't stall the API; devices are read in parallel; direct devices use their own
host, port and timeout, aggregator devices the aggregator settings (see the second half).

Decoding:

Invariant guarded: only NATIVE points are decoded from the register map. STANDARDIZED and VIRTUAL
points are derived from stored readings, never from registers. (Before this, both got bogus
readings from whatever sat at their placeholder addresses 0-2 every cycle.)
A NATIVE point with record_enabled = false is not stored either; a point whose flag is unset (an
unsaved row, before the column default applies) is.
"""

import asyncio
import threading
from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import pytest
from pydantic import BaseModel

import helpers.modbus.poll_device as poll_device
from helpers.modbus.modbus_data_mapping import map_modbus_data_to_device_points
from schemas.api_models import DeviceListItem, PollingConfig
from schemas.db_models.orm_models import DevicePoint
from schemas.internal_models import RegisterMap
from services.modbus.client import shutdown_modbus_executor

NOW = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)


def point(point_id: int, category: str, record_enabled: bool | None = None) -> DevicePoint:
    return DevicePoint(
        id=point_id, site_id=1, device_id=1, name=f"p{point_id}", address=0, size=1,
        data_type="uint16", category=category, record_enabled=record_enabled,
    )


class TestOnlyNativePointsAreDecoded:
    @pytest.mark.parametrize("category", ["STANDARDIZED", "VIRTUAL"])
    def test_derived_point_gets_no_reading_from_the_register_map(self, category: str):
        readings = map_modbus_data_to_device_points(
            timestamp_dt=NOW,
            device_points_list=[point(1, "NATIVE"), point(2, category)],
            register_map=RegisterMap(values={0: 42}),
        )
        assert [(reading.device_point_id, reading.derived_value) for reading in readings] == [(1, 42.0)]


class TestOnlyRecordedPointsAreStored:
    def test_a_point_that_is_not_recorded_gets_no_reading(self):
        readings = map_modbus_data_to_device_points(
            timestamp_dt=NOW,
            device_points_list=[
                point(1, "NATIVE", record_enabled=True),
                point(2, "NATIVE", record_enabled=False),
                point(3, "NATIVE"),
            ],
            register_map=RegisterMap(values={0: 42}),
        )
        assert [reading.device_point_id for reading in readings] == [1, 3]


# --- Reading registers (helpers.modbus.poll_device.read_device_registers) -------------------
# Invariant guarded: Modbus reads run on the Modbus thread pool, never on the event loop. A
# device that is slow or dead must not stall the API (which shares the loop), and the devices
# of a site must really be read in parallel. A device's own timeout is used for direct reads;
# aggregator reads use the aggregator settings.

SAFETY_TIMEOUT_S = 5.0  # only so a regression fails instead of hanging; never reached when green


def make_device(
    *, read_from_aggregator: bool = False, timeout: float | None = 1.5, name: str = "bess-1"
) -> DeviceListItem:
    return DeviceListItem(
        device_id=7,
        site_id=1001,
        name=name,
        type="BESS",
        protocol="modbus_tcp",
        host="10.0.0.10",
        port=1502,
        timeout=timeout,
        server_address=3,
        read_from_aggregator=read_from_aggregator,
        created_at=NOW,
        updated_at=NOW,
    )


HOLDING_BLOCK = PollingConfig(poll_address=10, poll_count=2, poll_kind="holding")


class ReadCall(BaseModel):
    kind: str
    address: int
    count: int
    server_id: int
    host: str | None
    port: int | None
    timeout: float | None


@pytest.fixture(autouse=True)
def fresh_modbus_executor() -> Iterator[None]:
    """Each test gets its own Modbus thread pool."""
    shutdown_modbus_executor()
    yield
    shutdown_modbus_executor()


def install_fake_read(
    monkeypatch: pytest.MonkeyPatch,
    read: Callable[[ReadCall], list[int | bool]],
) -> None:
    """Replace the blocking ModbusClient.read_registers (our wrapper, not pymodbus)."""

    def fake_read_registers(
        kind: str,
        address: int,
        count: int,
        server_id: int,
        host: str | None,
        port: int | None,
        timeout: float | None = None,
    ) -> list[int | bool]:
        return read(ReadCall(
            kind=kind, address=address, count=count, server_id=server_id,
            host=host, port=port, timeout=timeout,
        ))

    monkeypatch.setattr(poll_device.modbus_client, "read_registers", fake_read_registers)


class TestReadsDoNotBlockTheEventLoop:
    async def test_the_loop_keeps_running_while_a_read_waits(self, monkeypatch: pytest.MonkeyPatch):
        loop_ran_during_read = threading.Event()

        def read_that_waits_for_the_loop(_: ReadCall) -> list[int | bool]:
            # Returns only once other code on the event loop has run, i.e. only if this read
            # is not holding the loop.
            assert loop_ran_during_read.wait(SAFETY_TIMEOUT_S), "the read blocked the event loop"
            return [1, 2]

        install_fake_read(monkeypatch, read_that_waits_for_the_loop)

        async def other_work_on_the_loop() -> None:
            loop_ran_during_read.set()

        values, _ = await asyncio.gather(
            poll_device.read_device_registers(make_device(), HOLDING_BLOCK),
            other_work_on_the_loop(),
        )

        assert values == [1, 2]

    async def test_reads_run_on_the_modbus_thread_pool(self, monkeypatch: pytest.MonkeyPatch):
        thread_names: list[str] = []

        def read_recording_its_thread(_: ReadCall) -> list[int | bool]:
            thread_names.append(threading.current_thread().name)
            return [0]

        install_fake_read(monkeypatch, read_recording_its_thread)

        await poll_device.read_device_registers(make_device(), HOLDING_BLOCK)

        assert thread_names[0].startswith("modbus-poll")


class TestDevicesAreReadConcurrently:
    async def test_two_devices_are_read_at_the_same_time(self, monkeypatch: pytest.MonkeyPatch):
        both_reads_in_flight = threading.Barrier(2, timeout=SAFETY_TIMEOUT_S)

        def read_that_waits_for_the_other(_: ReadCall) -> list[int | bool]:
            both_reads_in_flight.wait()  # BrokenBarrierError if the reads ran one after another
            return [0]

        install_fake_read(monkeypatch, read_that_waits_for_the_other)

        results = await asyncio.gather(
            poll_device.read_device_registers(make_device(name="bess-1"), HOLDING_BLOCK),
            poll_device.read_device_registers(make_device(name="bess-2"), HOLDING_BLOCK),
        )

        assert results == [[0], [0]]


class TestWhichEndpointAndTimeoutAreRead:
    async def read_once(self, monkeypatch: pytest.MonkeyPatch, device: DeviceListItem) -> ReadCall:
        calls: list[ReadCall] = []

        def recording_read(call: ReadCall) -> list[int | bool]:
            calls.append(call)
            return [0, 0]

        install_fake_read(monkeypatch, recording_read)
        await poll_device.read_device_registers(device, HOLDING_BLOCK)
        assert len(calls) == 1
        return calls[0]

    async def test_a_direct_device_is_read_at_its_own_host_with_its_own_timeout(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        call = await self.read_once(monkeypatch, make_device(timeout=1.5))

        assert call == ReadCall(
            kind="holding", address=10, count=2, server_id=3,
            host="10.0.0.10", port=1502, timeout=1.5,
        )

    @pytest.mark.parametrize("device_timeout", [None, 0.0])
    async def test_a_direct_device_without_a_timeout_uses_the_global_one(
        self, monkeypatch: pytest.MonkeyPatch, device_timeout: float | None
    ):
        call = await self.read_once(monkeypatch, make_device(timeout=device_timeout))

        assert call.timeout is None  # the client falls back to MODBUS_TIMEOUT_S

    async def test_an_aggregator_device_is_read_at_the_aggregator_with_the_global_timeout(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        call = await self.read_once(
            monkeypatch, make_device(read_from_aggregator=True, timeout=1.5)
        )

        assert (call.host, call.port, call.timeout) == (None, None, None)
        assert call.server_id == 3


class TestUnsupportedKindsAreRejected:
    async def test_discretes_are_rejected_before_any_read(self, monkeypatch: pytest.MonkeyPatch):
        calls: list[ReadCall] = []

        def recording_read(call: ReadCall) -> list[int | bool]:
            calls.append(call)
            return []

        install_fake_read(monkeypatch, recording_read)
        discretes_block = PollingConfig(poll_address=0, poll_count=1, poll_kind="discretes")

        with pytest.raises(ValueError, match="Invalid register kind"):
            await poll_device.read_device_registers(make_device(), discretes_block)

        assert calls == []
