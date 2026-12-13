"""The RICU seed (tests/seed_db/ricu_seed.py) describes the site as agreed during onboarding.

Invariants guarded: 15 devices, every one but the flywheel read from the RTAC aggregator (through
the site's vpn cloud link) and the flywheel read directly; each device has the agreed number of
NATIVE points, unique names and no two points sharing a register; CE+T 4 and EOS 2 are CE+T 3 and
EOS 1 shifted by their block offsets; severities sit only on ALARM points; and every standardized
link names a standardized point of the device's type and a NATIVE point on the same device.
"""

import pytest
from seed_db.ricu_seed import (
    AGGREGATOR_HOST,
    CET_3,
    CET_4,
    EOS_2_OFFSET,
    FLYWHEEL_HOST,
    RICU_DEVICES,
    SITE_NAME,
    cet_ac_points,
    cet_battery_points,
    cet_pv_points,
    eos_points,
    ricu_seed_data,
)

from helpers.device_points.address_overlap import NativePointRange, validate_no_register_overlap
from helpers.device_points.device_standardized_points import generate_standardized_points
from schemas.api_models import DevicePointCreateRequest

EXPECTED_POINT_COUNTS = {
    "Relay M – Main": 11,
    "Relay 1 – Delta/Invinity": 11,
    "Relay 2 – Solar": 11,
    "Relay 3 – Panel BATT 1": 11,
    "Relay 4 – Panel CAP 1": 11,
    "CE+T 3 Port 1 – AC Grid": 42,
    "CE+T 3 Port 2 – EOS 1": 19,
    "CE+T 3 Port 3 – PV": 23,
    "CE+T 4 Port 1 – AC Grid": 42,
    "CE+T 4 Port 2 – EOS 2": 19,
    "CE+T 4 Port 3 – PV": 23,
    "EOS 1": 24,
    "EOS 2": 24,
    "Invinity 1": 12,
    "Flywheel": 33,
}


def _addresses(points: list[DevicePointCreateRequest]) -> dict[str, int]:
    return {point.name: point.address or 0 for point in points}


class TestSiteAndDevices:
    def test_one_cloud_site_with_a_vpn_link_to_the_aggregator(self):
        data = ricu_seed_data()
        assert [site.name for site in data.sites] == [SITE_NAME]
        assert data.sites[0].acquisition_mode == "cloud"
        link = data.cloud_links[SITE_NAME]
        assert (link.aggregator_host, link.aggregator_port, link.link_type) == (
            AGGREGATOR_HOST,
            502,
            "vpn",
        )

    def test_the_agreed_devices(self):
        names = [seed_device.device.name for seed_device in ricu_seed_data().devices]
        assert sorted(names) == sorted(EXPECTED_POINT_COUNTS)
        assert len(set(names)) == len(names)

    def test_only_the_flywheel_is_read_directly(self):
        devices = {
            seed_device.device.name: seed_device.device for seed_device in ricu_seed_data().devices
        }
        flywheel = devices.pop("Flywheel")
        assert (flywheel.host, flywheel.read_from_aggregator) == (FLYWHEEL_HOST, False)
        assert all(
            device.read_from_aggregator and device.host == AGGREGATOR_HOST
            for device in devices.values()
        )


class TestPoints:
    @pytest.mark.parametrize("device_name", sorted(EXPECTED_POINT_COUNTS))
    def test_count_names_and_registers(self, device_name: str):
        points = ricu_seed_data().device_points[device_name]
        assert len(points) == EXPECTED_POINT_COUNTS[device_name]
        assert len({point.name for point in points}) == len(points)
        validate_no_register_overlap(
            [
                NativePointRange(
                    name=point.name,
                    poll_kind=point.poll_kind,
                    address=point.address or 0,
                    size=point.size,
                )
                for point in points
            ]
        )

    def test_site_total(self):
        assert sum(len(points) for points in ricu_seed_data().device_points.values()) == 316

    def test_severity_only_on_alarm_points(self):
        for points in ricu_seed_data().device_points.values():
            for point in points:
                if point.severity is not None:
                    assert point.point_class == "ALARM", point.name

    @pytest.mark.parametrize("build", [cet_ac_points, cet_battery_points, cet_pv_points])
    def test_cet_4_is_cet_3_shifted(self, build):
        cet_3 = _addresses(build(CET_3))
        cet_4 = _addresses(build(CET_4))
        assert cet_3.keys() == cet_4.keys()
        for name, address in cet_3.items():
            shift = (
                CET_4.binary_base - CET_3.binary_base
                if address >= CET_3.binary_base
                else CET_4.analog_base - CET_3.analog_base
            )
            assert cet_4[name] == address + shift, name

    def test_eos_2_is_eos_1_shifted(self):
        eos_1 = _addresses(eos_points(0))
        assert _addresses(eos_points(EOS_2_OFFSET)) == {
            name: address + EOS_2_OFFSET for name, address in eos_1.items()
        }


class TestPointLinks:
    def test_every_link_names_a_standardized_and_a_native_point_of_its_device(self):
        native_names = {
            device_name: {point.name for point in points}
            for device_name, points in ricu_seed_data().device_points.items()
        }
        for device in RICU_DEVICES:
            standardized_names = {
                point.name for point in generate_standardized_points(device.type, 0, 0)
            }
            for standardized_point, (source_point, _unit) in device.links.items():
                assert standardized_point in standardized_names, (device.name, standardized_point)
                assert source_point in native_names[device.name], (device.name, source_point)

    def test_links_resolve_to_their_own_device(self):
        requested: list[tuple[str, str]] = []

        def point_id(device_name: str, point_name: str) -> int:
            requested.append((device_name, point_name))
            return len(requested)

        links = ricu_seed_data().point_links(point_id)
        assert len(links) == sum(len(device.links) for device in RICU_DEVICES)
        assert [device_name for device_name, _ in requested] == [link.device_name for link in links]
