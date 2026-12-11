"""
Reading a device and turning it into a batch, as backend-ot's poller does.

Invariants guarded: one_based devices read one address lower and keep configured addresses in the
map; ranges over 125 registers are chunked; a failed range leaves only its own points unreadable;
unrecorded points are never reported; a device with every point unreadable queues nothing; each
read says how many ranges failed and the latest error, and the device's state follows from it.
"""

import asyncio

from fakes import FakeReader, device, point

from edge_collector.device_health import read_state
from edge_collector.modbus_reader import read_device_registers
from edge_collector.poll import poll_device


class TestRegisters:
    def test_one_based_reads_one_lower_and_keys_by_configured_address(self) -> None:
        reader = FakeReader({("holding", 99): 7})
        read = asyncio.run(read_device_registers(reader, device(holding=[(100, 1)], address_mode="one_based")))
        assert reader.calls == [("holding", 99, 1)]
        assert read.registers == {100: 7}

    def test_long_ranges_are_chunked_at_125(self) -> None:
        reader = FakeReader({})
        asyncio.run(read_device_registers(reader, device(holding=[(0, 300)])))
        assert reader.calls == [("holding", 0, 125), ("holding", 125, 125), ("holding", 250, 50)]

    def test_a_failed_range_is_left_out(self) -> None:
        reader = FakeReader({("holding", 0): 1, ("holding", 50): 2}, failing={50})
        read = asyncio.run(read_device_registers(reader, device(holding=[(0, 1), (50, 1)])))
        assert read.registers == {0: 1}
        assert (read.ranges, read.failed_ranges) == (2, 1)
        assert read.error == "holding 50+1: device not answering"
        assert read_state(read) == "partial"

    def test_all_ranges_read_is_ok_and_none_read_is_failing(self) -> None:
        healthy = asyncio.run(read_device_registers(FakeReader({}), device(holding=[(0, 1)])))
        dead = asyncio.run(read_device_registers(FakeReader({}, failing={0}), device(holding=[(0, 1)])))
        assert (read_state(healthy), healthy.error) == ("ok", None)
        assert read_state(dead) == "failing"


class TestBatch:
    def test_batch_holds_recorded_points(self) -> None:
        reader = FakeReader({("holding", 0): 5, ("holding", 1): 6})
        polled = device(points=[point(11, 0), point(12, 1), point(13, 2, record_enabled=False)])
        batch = asyncio.run(poll_device(reader, polled)).batch
        assert batch is not None
        assert [(reading.device_point_id, reading.value) for reading in batch.readings] == [(11, 5.0), (12, 6.0)]
        assert batch.timestamp.tzinfo is not None

    def test_unreadable_point_is_null(self) -> None:
        reader = FakeReader({("holding", 0): 5})
        batch = asyncio.run(poll_device(reader, device(points=[point(11, 0), point(12, 9, data_type="uint32", size=2)]))).batch
        assert batch is not None
        assert [reading.value for reading in batch.readings] == [5.0, None]

    def test_nothing_readable_queues_nothing(self) -> None:
        reader = FakeReader({}, failing={0})
        polled = asyncio.run(poll_device(reader, device()))
        assert polled.batch is None
        assert polled.read is not None and read_state(polled.read) == "failing"

    def test_no_recorded_points_reads_nothing(self) -> None:
        reader = FakeReader({})
        polled = asyncio.run(poll_device(reader, device(points=[point(11, 0, record_enabled=False)])))
        assert (polled.batch, polled.read) == (None, None)
        assert reader.calls == []
