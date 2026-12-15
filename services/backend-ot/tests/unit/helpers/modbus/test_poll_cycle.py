"""Unit tests for planning a poll cycle (helpers.modbus.poll_cycle).

Invariants guarded: every endpoint (host:port) gets exactly one lane, across sites, so it is read
over one connection; an aggregator device is read at its site's cloud link, else the global
aggregator, and any other device at its own address; scan ranges become read requests of at most
MODBUS_MAX_REGISTERS_PER_READ, shifted down by one on the wire for one_based devices; only
poll-enabled, undeleted devices with scan ranges and live NATIVE points are read; a device whose
read failed last cycle is read last; a lane's timeout follows the devices it reads.
"""

from datetime import UTC, datetime

from constants.modbus import MODBUS_MAX_REGISTERS_PER_READ
from helpers.modbus.poll_cycle import build_poll_cycle, scan_range_chunks
from schemas.api_models import CloudLinkResponse, DeviceScanRanges, DeviceWithPoints, RegisterRange
from schemas.internal_models import EndpointLane, ModbusEndpoint, RegisterChunk, SitePollInput
from unit.site_fixtures import make_device, make_point

AGGREGATOR = ModbusEndpoint(host="aggregator", port=502)
DEFAULT_TIMEOUT_S = 5.0
NOW = datetime(2026, 12, 12, tzinfo=UTC)
ONE_HOLDING_RANGE = DeviceScanRanges(holding=[RegisterRange(start_index=10, count=2)])


def device(
    device_id: int,
    *,
    read_from_aggregator: bool = True,
    host: str = "10.0.0.1",
    port: int = 502,
    timeout: float | None = None,
    **updates: object,
) -> DeviceWithPoints:
    return make_device(device_id, [make_point(device_id * 10, device_id, "P")]).model_copy(
        update={
            "read_from_aggregator": read_from_aggregator,
            "host": host,
            "port": port,
            "timeout": timeout,
            "scan_ranges": ONE_HOLDING_RANGE,
            **updates,
        }
    )


def site(
    site_id: int, devices: list[DeviceWithPoints], link_host: str | None = None
) -> SitePollInput:
    link = (
        CloudLinkResponse(
            site_id=site_id,
            aggregator_host=link_host,
            aggregator_port=502,
            link_type="vpn",
            allow_list_risk_accepted=False,
            created_at=NOW,
            updated_at=NOW,
        )
        if link_host is not None
        else None
    )
    return SitePollInput(
        site_id=site_id, site_name=f"site-{site_id}", devices=devices, cloud_link=link
    )


def plan(sites: list[SitePollInput], read_last: frozenset[int] = frozenset()) -> list[EndpointLane]:
    return build_poll_cycle(sites, AGGREGATOR, DEFAULT_TIMEOUT_S, read_last)


def lanes_by_label(lanes: list[EndpointLane]) -> dict[str, list[int]]:
    return {lane.endpoint.label: [read.device_id for read in lane.devices] for lane in lanes}


class TestOneLanePerEndpoint:
    def test_aggregator_devices_of_a_site_without_a_link_share_the_global_aggregator_lane(self):
        lanes = plan([site(1, [device(1), device(2)])])

        assert lanes_by_label(lanes) == {"aggregator:502": [1, 2]}

    def test_a_cloud_link_moves_the_sites_aggregator_devices_to_the_link(self):
        lanes = plan([site(1, [device(1)], link_host="192.168.168.201")])

        assert lanes_by_label(lanes) == {"192.168.168.201:502": [1]}

    def test_a_direct_device_is_read_at_its_own_address(self):
        lanes = plan(
            [
                site(
                    1,
                    [device(1), device(2, read_from_aggregator=False, host="10.9.9.9", port=1502)],
                )
            ]
        )

        assert lanes_by_label(lanes) == {"aggregator:502": [1], "10.9.9.9:1502": [2]}

    def test_two_sites_on_one_endpoint_share_its_lane(self):
        lanes = plan(
            [
                site(2, [device(3)], link_host="10.1.1.1"),
                site(1, [device(1)], link_host="10.1.1.1"),
            ]
        )

        assert lanes_by_label(lanes) == {"10.1.1.1:502": [1, 3]}

    def test_a_direct_device_at_the_aggregators_address_shares_its_lane(self):
        lanes = plan(
            [
                site(
                    1,
                    [device(1), device(2, read_from_aggregator=False, host="10.1.1.1")],
                    link_host="10.1.1.1",
                )
            ]
        )

        assert lanes_by_label(lanes) == {"10.1.1.1:502": [1, 2]}

    def test_a_lane_carries_the_unit_id_site_and_live_native_points(self):
        live = make_point(1, 1, "LIVE")
        deleted = make_point(2, 1, "GONE").model_copy(update={"deleted_at": NOW})
        polled = device(1, server_address=7).model_copy(
            update={"points": make_device(1, [live, deleted]).points}
        )

        [lane] = plan([site(4, [polled])])

        [read] = lane.devices
        assert (read.site_id, read.site_name, read.unit_id) == (4, "site-4", 7)
        assert [point.name for point in read.points] == ["LIVE"]


class TestWhatIsRead:
    def test_devices_that_cannot_be_read_are_left_out(self):
        no_points = device(2).model_copy(update={"points": make_device(2, []).points})
        lanes = plan(
            [
                site(
                    1,
                    [
                        device(1),
                        no_points,
                        device(3, poll_enabled=False),
                        device(4, deleted_at=NOW),
                        device(5, scan_ranges=None),
                        device(6, scan_ranges=DeviceScanRanges()),
                    ],
                )
            ]
        )

        assert lanes_by_label(lanes) == {"aggregator:502": [1]}

    def test_no_readable_device_means_no_lane(self):
        assert plan([site(1, [device(1, poll_enabled=False)])]) == []


class TestReadOrder:
    def test_a_device_that_failed_last_cycle_is_read_last(self):
        lanes = plan([site(1, [device(1), device(2), device(3)])], read_last=frozenset({1}))

        assert lanes_by_label(lanes) == {"aggregator:502": [2, 3, 1]}


class TestLaneTimeout:
    def test_an_aggregator_lane_uses_the_global_timeout_even_if_a_device_has_its_own(self):
        [lane] = plan([site(1, [device(1, timeout=1.0)])])

        assert lane.timeout_s == DEFAULT_TIMEOUT_S

    def test_a_direct_lane_uses_its_devices_longest_timeout(self):
        [lane] = plan(
            [
                site(
                    1,
                    [
                        device(1, read_from_aggregator=False, timeout=1.5),
                        device(2, read_from_aggregator=False, timeout=2.5),
                    ],
                )
            ]
        )

        assert lane.timeout_s == 2.5

    def test_a_direct_device_without_a_timeout_uses_the_global_one(self):
        [lane] = plan([site(1, [device(1, read_from_aggregator=False, timeout=None)])])

        assert lane.timeout_s == DEFAULT_TIMEOUT_S


class TestChunks:
    def test_a_long_range_is_split_into_reads_of_at_most_the_maximum(self):
        count = MODBUS_MAX_REGISTERS_PER_READ + 5
        chunks = scan_range_chunks(
            DeviceScanRanges(input=[RegisterRange(start_index=100, count=count)]), "zero_based"
        )

        assert chunks == [
            RegisterChunk(
                poll_kind="input",
                start_index=100,
                count=MODBUS_MAX_REGISTERS_PER_READ,
                request_address=100,
            ),
            RegisterChunk(
                poll_kind="input",
                start_index=100 + MODBUS_MAX_REGISTERS_PER_READ,
                count=5,
                request_address=100 + MODBUS_MAX_REGISTERS_PER_READ,
            ),
        ]

    def test_one_based_devices_are_read_one_address_lower_on_the_wire(self):
        [chunk] = scan_range_chunks(
            DeviceScanRanges(holding=[RegisterRange(start_index=1, count=4)]), "one_based"
        )

        assert (chunk.start_index, chunk.request_address) == (1, 0)

    def test_kinds_are_read_holding_then_input_then_coils(self):
        chunks = scan_range_chunks(
            DeviceScanRanges(
                coils=[RegisterRange(start_index=0, count=8)],
                input=[RegisterRange(start_index=0, count=1)],
                holding=[RegisterRange(start_index=0, count=1)],
            ),
            "zero_based",
        )

        assert [chunk.poll_kind for chunk in chunks] == ["holding", "input", "coils"]
