"""
Sorting an edge collector's upload against the current poll plan, and storing what is kept.

Invariants guarded: only recorded points the plan still lists on the batch's device are stored;
everything else is reported as dropped; a batch from the future or for a device no longer in the
plan is dropped whole; kept batches go through acquisition.store_readings oldest first.
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest

from constants.edge import EDGE_READINGS_MAX_FUTURE_SKEW
from edge.ingest import SortedUpload, sort_upload, store_upload
from helpers.modbus.store_data_readings import DbStoreResult
from schemas.api_models.requests import DeviceScanRanges
from schemas.edge import (
    EdgeDeviceBatch,
    EdgePointValue,
    EdgePollDevice,
    EdgePollPlan,
    EdgePollPoint,
    EdgeReadingsUpload,
)
from unit.site_fixtures import SITE_ID

NOW = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)


def planned_point(point_id: int, record_enabled: bool = True) -> EdgePollPoint:
    return EdgePollPoint(
        device_point_id=point_id, name=f"p{point_id}", address=point_id, size=1, data_type="uint16",
        byte_order="big", word_order="msw_first", record_enabled=record_enabled,
    )


PLAN = EdgePollPlan(
    site_id=SITE_ID,
    fingerprint="3@now",
    devices=[
        EdgePollDevice(
            device_id=1, name="meter", host="10.0.0.1", port=502, server_address=1,
            modbus_address_mode="zero_based", scan_ranges=DeviceScanRanges(),
            points=[planned_point(11), planned_point(12), planned_point(13, record_enabled=False)],
        )
    ],
)


def batch(device_id: int, readings: list[tuple[int, float | None]], at: datetime = NOW) -> EdgeDeviceBatch:
    return EdgeDeviceBatch(
        device_id=device_id,
        timestamp=at,
        readings=[EdgePointValue(device_point_id=point_id, value=value) for point_id, value in readings],
    )


def sort(*batches: EdgeDeviceBatch) -> SortedUpload:
    return sort_upload(SITE_ID, PLAN, EdgeReadingsUpload(fingerprint="2@old", batches=list(batches)), NOW)


class TestKept:
    def test_points_in_the_plan_are_kept(self) -> None:
        result = sort(batch(1, [(11, 1.5), (12, None)]))
        (kept,) = result.batches
        assert (kept.site_id, kept.device_id, kept.device_name, kept.timestamp) == (SITE_ID, 1, "meter", NOW)
        assert [(r.device_point_id, r.derived_value) for r in kept.readings] == [(11, 1.5), (12, None)]
        assert result.rejected_point_ids == []
        assert result.rejected_batches == 0

    def test_a_point_sent_twice_keeps_the_last_value(self) -> None:
        (kept,) = sort(batch(1, [(11, 1.0), (11, 2.0)])).batches
        assert [(r.device_point_id, r.derived_value) for r in kept.readings] == [(11, 2.0)]

    def test_a_little_clock_drift_is_accepted(self) -> None:
        assert len(sort(batch(1, [(11, 1.0)], at=NOW + EDGE_READINGS_MAX_FUTURE_SKEW)).batches) == 1


class TestDropped:
    def test_points_not_in_the_plan_are_reported(self) -> None:
        result = sort(batch(1, [(11, 1.0), (99, 2.0), (98, 3.0)]))
        assert [r.device_point_id for r in result.batches[0].readings] == [11]
        assert result.rejected_point_ids == [98, 99]

    def test_a_point_of_another_device_is_dropped(self) -> None:
        other_plan_device_point = 11
        result = sort_upload(
            SITE_ID,
            PLAN.model_copy(update={"devices": [*PLAN.devices, PLAN.devices[0].model_copy(update={"device_id": 2, "points": []})]}),
            EdgeReadingsUpload(fingerprint="x", batches=[batch(2, [(other_plan_device_point, 1.0)])]),
            NOW,
        )
        assert result.batches == []
        assert result.rejected_point_ids == [11]

    def test_unrecorded_points_are_dropped(self) -> None:
        result = sort(batch(1, [(13, 1.0)]))
        assert result.batches == []
        assert result.rejected_point_ids == [13]

    def test_unknown_device_drops_the_batch(self) -> None:
        result = sort(batch(7, [(11, 1.0)]), batch(1, [(12, 2.0)]))
        assert [b.device_id for b in result.batches] == [1]
        assert result.rejected_batches == 1

    def test_future_batch_is_dropped(self) -> None:
        result = sort(batch(1, [(11, 1.0)], at=NOW + EDGE_READINGS_MAX_FUTURE_SKEW + timedelta(seconds=1)))
        assert result.batches == []
        assert result.rejected_batches == 1


class TestStore:
    @pytest.mark.asyncio
    async def test_stores_oldest_first_and_reports(self) -> None:
        sorted_upload = sort(batch(1, [(11, 1.0)], at=NOW), batch(1, [(12, 2.0)], at=NOW - timedelta(minutes=1)))
        store = AsyncMock(return_value=DbStoreResult(successful=1, failed=0))
        with patch("edge.ingest.store_readings", store):
            result = await store_upload(sorted_upload, "3@now")
        assert [call.args[0].timestamp for call in store.await_args_list] == [NOW - timedelta(minutes=1), NOW]
        assert (result.stored, result.fingerprint, result.latest_timestamp) == (2, "3@now", NOW)

    @pytest.mark.asyncio
    async def test_nothing_kept_stores_nothing(self) -> None:
        store = AsyncMock()
        with patch("edge.ingest.store_readings", store):
            result = await store_upload(sort(batch(7, [(11, 1.0)])), "3@now")
        store.assert_not_awaited()
        assert (result.stored, result.rejected_batches, result.latest_timestamp) == (0, 1, None)
