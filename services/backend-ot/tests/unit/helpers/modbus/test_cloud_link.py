"""Unit tests for applying a site's cloud link before the poller reads it (helpers.modbus.cloud_link).

Invariants guarded: without a link nothing changes; with one, every aggregator device is read at the
link's address with the global timeout, and devices read directly keep their own address and timeout.
"""

from datetime import UTC, datetime

from helpers.modbus.cloud_link import route_through_cloud_link
from schemas.api_models import CloudLinkResponse, DeviceListItem

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)

LINK = CloudLinkResponse(
    site_id=1,
    aggregator_host="10.8.0.12",
    aggregator_port=1502,
    link_type="vpn",
    allow_list_risk_accepted=False,
    created_at=NOW,
    updated_at=NOW,
)


def device(device_id: int, read_from_aggregator: bool) -> DeviceListItem:
    return DeviceListItem.model_validate(
        {
            "device_id": device_id,
            "site_id": 1,
            "name": f"dev{device_id}",
            "type": "BESS",
            "protocol": "modbus_tcp",
            "host": "192.168.1.20",
            "port": 502,
            "timeout": 3,
            "server_address": device_id,
            "poll_enabled": True,
            "read_from_aggregator": read_from_aggregator,
            "created_at": NOW,
            "updated_at": NOW,
        }
    )


class TestRouteThroughCloudLink:
    def test_without_a_link_nothing_changes(self):
        devices = [device(1, True), device(2, False)]
        assert route_through_cloud_link(devices, None) == devices

    def test_aggregator_devices_read_the_link_address_with_the_global_timeout(self):
        [routed] = route_through_cloud_link([device(1, True)], LINK)

        assert (routed.host, routed.port) == ("10.8.0.12", 1502)
        assert routed.read_from_aggregator is False
        assert routed.timeout is None
        assert routed.server_address == 1  # the unit id still selects the device behind the aggregator

    def test_direct_devices_keep_their_own_address(self):
        direct = device(2, False)
        assert route_through_cloud_link([direct], LINK) == [direct]
