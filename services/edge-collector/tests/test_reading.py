"""
Reading a device and turning it into a batch, as backend-ot's poller does.

Invariants guarded: one_based devices read one address lower and keep configured addresses in the
map; ranges over 125 registers are chunked; a failed range leaves only its own points unreadable;
unrecorded points are never reported; a device with every point unreadable queues nothing.
"""

import asyncio

from fakes import FakeReader, device, point

from edge_collector.modbus_reader import read_device_registers
from edge_collector.poll import poll_device


class TestRegisters:
    def test_one_based_reads_one_lower_and_keys_by_configured_address(self) -> None:
        reader = FakeReader({("holding", 99): 7})
        register_map = asyncio.run(read_device_registers(reader, device(holding=[(100, 1)], address_mode="one_based")))
        assert reader.calls == [("holding", 99, 1)]
        assert register_map == {100: 7}

    def test_long_ranges_are_chunked_at_125(self) -> None:
        reader = FakeReader({})
        asyncio.run(read_device_registers(reader, device(holding=[(0, 300)])))
        assert reader.calls == [("holding", 0, 125), ("holding", 125, 125), ("holding", 250, 50)]

    def test_a_failed_range_is_left_out(self) -> None:
        reader = FakeReader({("holding", 0): 1, ("holding", 50): 2}, failing={50})
        register_map = asyncio.run(read_device_registers(reader, device(holding=[(0, 1), (50, 1)])))
        assert register_map == {0: 1}


class TestBatch:
    def test_batch_holds_recorded_points(self) -> None:
        reader = FakeReader({("holding", 0): 5, ("holding", 1): 6})
        polled = device(points=[point(11, 0), point(12, 1), point(13, 2, record_enabled=False)])
        batch = asyncio.run(poll_device(reader, polled))
        assert batch is not None
        assert [(reading.device_point_id, reading.value) for reading in batch.readings] == [(11, 5.0), (12, 6.0)]
        assert batch.timestamp.tzinfo is not None

    def test_unreadable_point_is_null(self) -> None:
        reader = FakeReader({("holding", 0): 5})
        batch = asyncio.run(poll_device(reader, device(points=[point(11, 0), point(12, 9, data_type="uint32", size=2)])))
        assert batch is not None
        assert [reading.value for reading in batch.readings] == [5.0, None]

    def test_nothing_readable_queues_nothing(self) -> None:
        reader = FakeReader({}, failing={0})
        assert asyncio.run(poll_device(reader, device())) is None

    def test_no_recorded_points_reads_nothing(self) -> None:
        reader = FakeReader({})
        assert asyncio.run(poll_device(reader, device(points=[point(11, 0, record_enabled=False)]))) is None
        assert reader.calls == []
