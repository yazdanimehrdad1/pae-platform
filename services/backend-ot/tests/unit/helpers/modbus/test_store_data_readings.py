"""Unit tests for the readings writer (helpers.modbus.store_data_readings).

Invariants guarded: a poll's readings go in one bulk insert; if the bulk insert fails (a DB
error), every reading is retried one by one so the good rows still land, and the result counts
what was stored and what failed and says the fallback was used; an empty poll touches nothing.
The DB wrappers (db.register_readings) are replaced with in-memory fakes.
"""

from datetime import UTC, datetime

import pytest

import helpers.modbus.store_data_readings as store_data_readings
from helpers.modbus.store_data_readings import DbStoreResult, store_device_data_in_db
from schemas.db_models.orm_models import DevicePointsReading

NOW = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)


def reading(point_id: int) -> DevicePointsReading:
    return DevicePointsReading(timestamp=NOW, site_id=1, device_id=7, device_point_id=point_id)


class FakeReadingsTable:
    """Stands in for db.register_readings: records calls; the bulk insert can fail, and single
    inserts fail for the point ids listed in `failing_point_ids`."""

    def __init__(self, bulk_error: Exception | None = None, failing_point_ids: set[int] | None = None) -> None:
        self.bulk_error = bulk_error
        self.failing_point_ids = failing_point_ids or set()
        self.bulk_calls: list[list[DevicePointsReading]] = []
        self.single_calls: list[int] = []

    async def insert_batch(
        self, site_id: int | None, device_id: int, points_readings_list: list[DevicePointsReading], timestamp_dt: datetime
    ) -> int:
        self.bulk_calls.append(points_readings_list)
        if self.bulk_error is not None:
            raise self.bulk_error
        return len(points_readings_list)

    async def insert_single(self, site_id: int | None, device_id: int, reading: DevicePointsReading) -> bool:
        self.single_calls.append(reading.device_point_id)
        return reading.device_point_id not in self.failing_point_ids


def install(monkeypatch: pytest.MonkeyPatch, table: FakeReadingsTable) -> FakeReadingsTable:
    monkeypatch.setattr(store_data_readings, "insert_register_readings_batch", table.insert_batch)
    monkeypatch.setattr(store_data_readings, "insert_register_reading_single", table.insert_single)
    return table


async def store(readings: list[DevicePointsReading]) -> DbStoreResult:
    return await store_device_data_in_db(
        device_id=7, site_id=1, points_readings_list=readings, timestamp_dt=NOW, device_name="bess"
    )


class TestBulkInsert:
    async def test_all_readings_go_in_one_bulk_insert(self, monkeypatch: pytest.MonkeyPatch):
        table = install(monkeypatch, FakeReadingsTable())
        readings = [reading(1), reading(2), reading(3)]

        result = await store(readings)

        assert result == DbStoreResult(successful=3, failed=0, used_fallback=False)
        assert table.bulk_calls == [readings]
        assert table.single_calls == []

    async def test_an_empty_poll_writes_nothing(self, monkeypatch: pytest.MonkeyPatch):
        table = install(monkeypatch, FakeReadingsTable())

        assert await store([]) == DbStoreResult(successful=0, failed=0)
        assert table.bulk_calls == [] and table.single_calls == []


class TestFallback:
    async def test_a_failed_bulk_insert_retries_each_reading(self, monkeypatch: pytest.MonkeyPatch):
        table = install(monkeypatch, FakeReadingsTable(bulk_error=RuntimeError("connection reset")))

        result = await store([reading(1), reading(2)])

        assert result == DbStoreResult(successful=2, failed=0, used_fallback=True)
        assert table.single_calls == [1, 2]

    async def test_good_rows_land_when_some_rows_fail(self, monkeypatch: pytest.MonkeyPatch):
        table = install(
            monkeypatch, FakeReadingsTable(bulk_error=RuntimeError("fk violation"), failing_point_ids={2})
        )

        result = await store([reading(1), reading(2), reading(3)])

        assert result == DbStoreResult(successful=2, failed=1, used_fallback=True)
        assert table.single_calls == [1, 2, 3]

    async def test_every_row_failing_is_reported(self, monkeypatch: pytest.MonkeyPatch):
        install(monkeypatch, FakeReadingsTable(bulk_error=RuntimeError("db down"), failing_point_ids={1, 2}))

        assert await store([reading(1), reading(2)]) == DbStoreResult(successful=0, failed=2, used_fallback=True)
