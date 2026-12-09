"""Unit tests for the acquisition seam (acquisition.store_readings).

Invariant guarded: every acquisition path hands its readings over as a ReadingBatch, and the
batch reaches the readings writer as rows carrying the batch's site, device and source timestamp,
one per point, with each point's value unchanged (null included). The writer is a fake.
"""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

import acquisition.store_readings as store_readings_module
from acquisition.store_readings import store_readings
from helpers.modbus.store_data_readings import DbStoreResult
from schemas.acquisition import BatchReading, ReadingBatch
from schemas.db_models.orm_models import DevicePointsReading

SOURCE_TIME = datetime(2026, 12, 7, 9, 30, 0, tzinfo=UTC)


class FakeWriter:
    """Stands in for store_device_data_in_db: records each call and stores everything."""

    def __init__(self) -> None:
        self.calls: list[tuple[int, int, list[DevicePointsReading], datetime, str]] = []

    async def __call__(
        self,
        device_id: int,
        site_id: int,
        points_readings_list: list[DevicePointsReading],
        timestamp_dt: datetime,
        device_name: str = "",
    ) -> DbStoreResult:
        self.calls.append((device_id, site_id, points_readings_list, timestamp_dt, device_name))
        return DbStoreResult(successful=len(points_readings_list), failed=0)


@pytest.fixture
def writer(monkeypatch: pytest.MonkeyPatch) -> FakeWriter:
    fake = FakeWriter()
    monkeypatch.setattr(store_readings_module, "store_device_data_in_db", fake)
    return fake


def batch(readings: list[BatchReading]) -> ReadingBatch:
    return ReadingBatch(site_id=3, device_id=7, device_name="bess", timestamp=SOURCE_TIME, readings=readings)


class TestStoreReadings:
    async def test_rows_carry_the_batch_site_device_and_source_time(self, writer: FakeWriter):
        readings = [
            BatchReading(device_point_id=11, derived_value=1.5),
            BatchReading(device_point_id=12, derived_value=None),
        ]

        result = await store_readings(batch(readings))

        assert result == DbStoreResult(successful=2, failed=0)
        [(device_id, site_id, rows, timestamp_dt, device_name)] = writer.calls
        assert (device_id, site_id, timestamp_dt, device_name) == (7, 3, SOURCE_TIME, "bess")
        assert [(row.site_id, row.device_id, row.timestamp) for row in rows] == [(3, 7, SOURCE_TIME)] * 2
        assert [(row.device_point_id, row.derived_value) for row in rows] == [(11, 1.5), (12, None)]

    async def test_an_empty_batch_reaches_the_writer_empty(self, writer: FakeWriter):
        result = await store_readings(batch([]))

        assert result == DbStoreResult(successful=0, failed=0)
        assert writer.calls[0][2] == []


class TestReadingBatch:
    def test_a_naive_timestamp_is_rejected(self):
        with pytest.raises(ValidationError):
            ReadingBatch(site_id=3, device_id=7, timestamp=datetime(2026, 12, 7, 9, 30), readings=[])

    def test_a_point_id_below_one_is_rejected(self):
        with pytest.raises(ValidationError):
            BatchReading(device_point_id=0, derived_value=1.0)
