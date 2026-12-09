"""
Building an edge collector's poll plan from the site's devices.

Invariants guarded: the plan holds only what the cloud poller would read (poll-enabled devices with
scan ranges, their NATIVE points not deleted); devices that read from the aggregator are read at the
pairing's aggregator address, others at their own.
"""

from datetime import UTC, datetime

from edge.poll_plan import build_poll_plan
from schemas.api_models import DevicePointResponse, DevicePointsCategoryGrouped, DeviceWithPoints
from schemas.api_models.requests import DeviceScanRanges, RegisterRange
from unit.site_fixtures import SITE_ID, make_device, make_point

RANGES = DeviceScanRanges(holding=[RegisterRange(start_index=0, count=10)])


def device(device_id: int, points: list[DevicePointResponse], **overrides: object) -> DeviceWithPoints:
    base = make_device(device_id, points).model_copy(update={"scan_ranges": RANGES, "read_from_aggregator": False})
    return base.model_copy(update=overrides)


def plan(devices: list[DeviceWithPoints], aggregator_host: str | None = None, aggregator_port: int = 502):
    return build_poll_plan(SITE_ID, "2@x", devices, aggregator_host, aggregator_port)


class TestWhichDevices:
    def test_poll_enabled_device_with_points_is_in(self) -> None:
        result = plan([device(1, [make_point(11, 1, "a")])])
        assert [d.device_id for d in result.devices] == [1]
        assert result.fingerprint == "2@x"
        assert result.site_id == SITE_ID

    def test_disabled_device_is_out(self) -> None:
        assert plan([device(1, [make_point(11, 1, "a")], poll_enabled=False)]).devices == []

    def test_device_without_scan_ranges_is_out(self) -> None:
        assert plan([device(1, [make_point(11, 1, "a")], scan_ranges=None)]).devices == []

    def test_device_without_native_points_is_out(self) -> None:
        standardized_only = device(1, []).model_copy(
            update={"points": DevicePointsCategoryGrouped(standardized=[make_point(11, 1, "s")])}
        )
        assert plan([standardized_only]).devices == []

    def test_deleted_points_are_out(self) -> None:
        deleted = make_point(12, 1, "b").model_copy(update={"deleted_at": datetime(2026, 1, 1, tzinfo=UTC)})
        result = plan([device(1, [make_point(11, 1, "a"), deleted])])
        assert [p.device_point_id for p in result.devices[0].points] == [11]


class TestPoints:
    def test_point_carries_what_decoding_needs(self) -> None:
        point = make_point(11, 1, "a").model_copy(
            update={"data_type": "float32", "size": 2, "byte_order": "little", "word_order": "lsw_first",
                    "scale_factor": 0.1, "record_enabled": False}
        )
        (planned,) = plan([device(1, [point])]).devices[0].points
        assert (planned.device_point_id, planned.address, planned.size, planned.data_type) == (11, 11, 2, "float32")
        assert (planned.byte_order, planned.word_order, planned.scale_factor) == ("little", "lsw_first", 0.1)
        assert planned.record_enabled is False

    def test_points_sorted_by_address(self) -> None:
        result = plan([device(1, [make_point(30, 1, "c"), make_point(10, 1, "a")])])
        assert [p.address for p in result.devices[0].points] == [10, 30]


class TestAddress:
    def test_own_host_when_not_reading_the_aggregator(self) -> None:
        planned = plan([device(1, [make_point(11, 1, "a")], timeout=2.5)], aggregator_host="192.168.1.10").devices[0]
        assert (planned.host, planned.port, planned.timeout) == ("10.0.0.1", 502, 2.5)

    def test_aggregator_address_when_reading_the_aggregator(self) -> None:
        aggregator_device = device(1, [make_point(11, 1, "a")], read_from_aggregator=True, timeout=2.5)
        planned = plan([aggregator_device], aggregator_host="192.168.1.10", aggregator_port=1502).devices[0]
        assert (planned.host, planned.port, planned.timeout) == ("192.168.1.10", 1502, None)

    def test_own_host_when_the_pairing_has_no_aggregator(self) -> None:
        aggregator_device = device(1, [make_point(11, 1, "a")], read_from_aggregator=True)
        planned = plan([aggregator_device], aggregator_host=None).devices[0]
        assert (planned.host, planned.port) == ("10.0.0.1", 502)
