"""Unit tests for one poll cycle of the cloud-mode sites (helpers.modbus.poll_sites).

Invariants guarded:
- different endpoints are read at the same time, and a slow lane doesn't hold up another's storing;
- lanes run on the Modbus thread pool, never on the event loop;
- what is stored is what the poller always stored: a failed range is stored as nulls, a device with
  no value at all stores nothing, and a refused connection stores nothing;
- an endpoint that keeps refusing is backed off.
The site loader, the lane reader (run_lane) and store_readings are fakes; no socket or DB is used.
"""

import asyncio
import threading
from collections.abc import Callable

import pytest

import helpers.modbus.poll_sites as poll_sites
from config import settings
from helpers.modbus.lane_history import LaneHistory
from helpers.modbus.store_data_readings import DbStoreResult
from schemas.acquisition import ReadingBatch
from schemas.api_models import DeviceScanRanges, DeviceWithPoints, RegisterRange, SiteResponse
from schemas.internal_models import (
    DeviceReadResult,
    EndpointLane,
    FailedScanRange,
    LaneResult,
    RegisterMap,
    SitePollInput,
)
from services.modbus.endpoint_gate import EndpointGate
from services.modbus.session import shutdown_modbus_executor
from unit.site_fixtures import make_device, make_point, make_site

SAFETY_TIMEOUT_S = 5.0  # only so a regression fails instead of hanging; never reached when green


def direct_device(
    device_id: int, host: str, point_addresses: tuple[int, ...] = (10,)
) -> DeviceWithPoints:
    points = [
        make_point(device_id * 100 + index, device_id, f"P{index}")
        for index, _ in enumerate(point_addresses)
    ]
    points = [
        point.model_copy(update={"address": address})
        for point, address in zip(points, point_addresses, strict=True)
    ]
    return make_device(device_id, points).model_copy(
        update={
            "read_from_aggregator": False,
            "host": host,
            "scan_ranges": DeviceScanRanges(holding=[RegisterRange(start_index=10, count=1)]),
        }
    )


LaneReader = Callable[[EndpointLane, float], LaneResult]


def read_everything(lane: EndpointLane, _cycle_end: float) -> LaneResult:
    return LaneResult(
        endpoint=lane.endpoint,
        connected=True,
        devices=[
            DeviceReadResult(
                device_id=device.device_id, register_map=RegisterMap(values={10: 7, 11: 8})
            )
            for device in lane.devices
        ],
    )


class Harness:
    def __init__(
        self, monkeypatch: pytest.MonkeyPatch, devices: list[DeviceWithPoints], reader: LaneReader
    ) -> None:
        self.stored: list[ReadingBatch] = []
        self.lane_threads: list[str] = []
        self.devices = devices

        async def load_site(site: SiteResponse) -> SitePollInput:
            return SitePollInput(site_id=site.site_id, site_name="RICU", devices=self.devices)

        async def store(batch: ReadingBatch) -> DbStoreResult:
            self.stored.append(batch)
            return DbStoreResult(successful=len(batch.readings), failed=0)

        def run_lane(lane: EndpointLane, cycle_end: float) -> LaneResult:
            self.lane_threads.append(threading.current_thread().name)
            return reader(lane, cycle_end)

        monkeypatch.setattr(poll_sites, "_load_site", load_site)
        monkeypatch.setattr(poll_sites, "store_readings", store)
        monkeypatch.setattr(poll_sites, "run_lane", run_lane)
        monkeypatch.setattr(poll_sites, "endpoint_gate", EndpointGate(sessions_per_endpoint=1))
        monkeypatch.setattr(
            poll_sites, "lane_history", LaneHistory(failures_before_backoff=2, backoff_cycles=3)
        )

    async def cycle(self) -> None:
        await poll_sites.poll_cloud_sites([make_site(profile=None)])

    def stored_values(self) -> dict[int, list[float | None]]:
        return {
            batch.device_id: [reading.derived_value for reading in batch.readings]
            for batch in self.stored
        }


@pytest.fixture(autouse=True)
def modbus_pool(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "modbus_poll_workers", 4)
    shutdown_modbus_executor()
    yield
    shutdown_modbus_executor()


class TestLanesRunInParallel:
    async def test_two_endpoints_are_read_at_the_same_time_on_the_modbus_pool(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        both_lanes_reading = threading.Barrier(2, timeout=SAFETY_TIMEOUT_S)

        def wait_for_the_other_lane(lane: EndpointLane, cycle_end: float) -> LaneResult:
            both_lanes_reading.wait()  # BrokenBarrierError if the lanes ran one after another
            return read_everything(lane, cycle_end)

        harness = Harness(
            monkeypatch,
            [direct_device(1, "10.0.0.1"), direct_device(2, "10.0.0.2")],
            wait_for_the_other_lane,
        )

        await harness.cycle()

        assert sorted(harness.stored_values()) == [1, 2]
        assert all(name.startswith("modbus-poll") for name in harness.lane_threads)

    async def test_a_slow_lane_does_not_hold_up_another_lanes_readings(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        fast_lane_stored = threading.Event()
        harness: Harness

        def slow_until_the_other_is_stored(lane: EndpointLane, cycle_end: float) -> LaneResult:
            if lane.endpoint.host == "10.0.0.1":
                assert fast_lane_stored.wait(
                    SAFETY_TIMEOUT_S
                ), "the fast lane waited for the slow one"
            return read_everything(lane, cycle_end)

        harness = Harness(
            monkeypatch,
            [direct_device(1, "10.0.0.1"), direct_device(2, "10.0.0.2")],
            slow_until_the_other_is_stored,
        )
        original_store = poll_sites.store_readings

        async def store_and_signal(batch: ReadingBatch) -> DbStoreResult:
            result = await original_store(batch)
            if batch.device_id == 2:
                fast_lane_stored.set()
            return result

        monkeypatch.setattr(poll_sites, "store_readings", store_and_signal)

        await harness.cycle()

        assert [batch.device_id for batch in harness.stored] == [2, 1]

    async def test_the_event_loop_keeps_running_while_a_lane_reads(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        loop_ran = threading.Event()

        def wait_for_the_loop(lane: EndpointLane, cycle_end: float) -> LaneResult:
            assert loop_ran.wait(SAFETY_TIMEOUT_S), "the lane blocked the event loop"
            return read_everything(lane, cycle_end)

        harness = Harness(monkeypatch, [direct_device(1, "10.0.0.1")], wait_for_the_loop)

        async def other_work() -> None:
            await asyncio.sleep(0)
            loop_ran.set()

        await asyncio.gather(harness.cycle(), other_work())

        assert harness.stored_values() == {1: [7.0]}


class TestWhatIsStored:
    async def test_a_failed_range_is_stored_as_nulls_next_to_what_was_read(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        def second_range_fails(lane: EndpointLane, _cycle_end: float) -> LaneResult:
            failed = FailedScanRange(
                poll_kind="holding", start_index=11, count=1, status_code=400, error_message="x"
            )
            return LaneResult(
                endpoint=lane.endpoint,
                connected=True,
                devices=[
                    DeviceReadResult(
                        device_id=1,
                        register_map=RegisterMap(values={10: 7}),
                        failed_ranges=[failed],
                    )
                ],
            )

        harness = Harness(
            monkeypatch,
            [direct_device(1, "10.0.0.1", point_addresses=(10, 11))],
            second_range_fails,
        )

        await harness.cycle()

        assert harness.stored_values() == {1: [7.0, None]}

    async def test_a_device_with_no_value_at_all_stores_nothing(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        def nothing_read(lane: EndpointLane, _cycle_end: float) -> LaneResult:
            return LaneResult(
                endpoint=lane.endpoint, connected=True, devices=[DeviceReadResult(device_id=1)]
            )

        harness = Harness(monkeypatch, [direct_device(1, "10.0.0.1")], nothing_read)

        await harness.cycle()

        assert harness.stored == []

    async def test_a_refused_connection_stores_nothing(self, monkeypatch: pytest.MonkeyPatch):
        def refused(lane: EndpointLane, _cycle_end: float) -> LaneResult:
            return LaneResult(
                endpoint=lane.endpoint, connected=False, devices=[DeviceReadResult(device_id=1)]
            )

        harness = Harness(monkeypatch, [direct_device(1, "10.0.0.1")], refused)

        await harness.cycle()

        assert harness.stored == []

    async def test_one_cycle_stores_every_device_at_the_same_timestamp(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        harness = Harness(
            monkeypatch,
            [direct_device(1, "10.0.0.1"), direct_device(2, "10.0.0.2")],
            read_everything,
        )

        await harness.cycle()

        assert len({batch.timestamp for batch in harness.stored}) == 1


class TestDeadEndpoints:
    async def test_an_endpoint_that_keeps_refusing_is_backed_off(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        def refused(lane: EndpointLane, _cycle_end: float) -> LaneResult:
            return LaneResult(
                endpoint=lane.endpoint, connected=False, devices=[DeviceReadResult(device_id=1)]
            )

        harness = Harness(monkeypatch, [direct_device(1, "10.0.0.1")], refused)

        for _ in range(4):
            await harness.cycle()

        # 2 failures, then every 3rd cycle: cycles 3 and 4 are skipped.
        assert len(harness.lane_threads) == 2


class TestOneLaneFailingUnexpectedly:
    async def test_the_other_lanes_still_store(self, monkeypatch: pytest.MonkeyPatch):
        def first_lane_breaks(lane: EndpointLane, cycle_end: float) -> LaneResult:
            if lane.endpoint.host == "10.0.0.1":
                raise RuntimeError("bug")
            return read_everything(lane, cycle_end)

        harness = Harness(
            monkeypatch,
            [direct_device(1, "10.0.0.1"), direct_device(2, "10.0.0.2")],
            first_lane_breaks,
        )

        await harness.cycle()

        assert sorted(harness.stored_values()) == [2]
