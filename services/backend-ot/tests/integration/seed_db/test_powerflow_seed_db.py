"""
Integration tests for the powerflow dev seed (`seed_db.py powerflow <site>`).

Invariant guarded: seeding powerflow's 2bess_1pv site creates its site (with its profile), its nine
devices with their served points and scan ranges, and its single line diagram whose links all
resolve; the seeded devices carry the same STANDARDIZED points as API-created ones, linked to
their served registers as the link endpoint would (a link changed through the API survives a
reseed); reseeding adds nothing; --replace deletes the site (only one powerflow seeded) and
seeds it fresh with only the demo points; the PV inverter gets its PV array config and the site its dev
location; it seeds six dashboards that fit the site, the first five ranked 1-5 (re-seeding adds none, and
one deleted comes back on the lowest free rank, after the others); and it coexists with the mock-modbus site (devices are matched within their site).
"""

import pytest
from pydantic import TypeAdapter
from seed_db.seed_db import NotAPowerflowSiteError, powerflow_seed_data, seed

from helpers.sites.sld import sld_link_errors
from integration.factories import create_device, create_site, link_url, standardized_points_by_name
from schemas.api_models import (
    DevicePointResponse,
    DeviceWithPoints,
    PvArrayConfigResponse,
    SiteResponse,
    SiteSldResponse,
    StandardizedPointLinkRequest,
)
from schemas.dashboards.api import SiteDashboardResponse

SITE_LIST = TypeAdapter(list[SiteResponse])
DEVICE_LIST = TypeAdapter(list[DeviceWithPoints])
POINT_LIST = TypeAdapter(list[DevicePointResponse])
PV_ARRAY_LIST = TypeAdapter(list[PvArrayConfigResponse])
DASHBOARD_LIST = TypeAdapter(list[SiteDashboardResponse])
POWERFLOW_SITE = "2bess_1pv"


async def site_named(client, name: str) -> SiteResponse:
    sites = SITE_LIST.validate_python((await client.get("/api/sites")).json())
    (site,) = [site for site in sites if site.name == name]
    return site


async def devices_of(client, site: SiteResponse) -> list[DeviceWithPoints]:
    response = await client.get(f"/api/devices/site/{site.site_id}/devices")
    assert response.status_code == 200, response.text
    return DEVICE_LIST.validate_python(response.json())


async def standardized_points(client, device: DeviceWithPoints) -> list[DevicePointResponse]:
    response = await client.get(
        f"/api/device-points/site/{device.site_id}/device/{device.device_id}",
        params={"category": "STANDARDIZED"},
    )
    assert response.status_code == 200, response.text
    return POINT_LIST.validate_python(response.json())


def unlinked(point: DevicePointResponse) -> DevicePointResponse:
    """The point as created, before the seed's link set its source, unit and scale."""
    return point.model_copy(update={"source_point_id": None, "unit": None, "scale_factor": None})


def point_shape(point: DevicePointResponse) -> tuple[object, ...]:
    return (
        point.name, point.address, point.size, point.data_type, point.category,
        point.scale_factor, point.unit, point.byte_order, point.word_order,
        point.point_class, point.severity,
    )


class TestPowerflowSeed:
    async def test_site_devices_and_points(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        assert site.profile == "powerflow_2bess_1pv"
        devices = {device.name: device for device in await devices_of(client, site)}
        assert set(devices) == {seed_device.device.name for seed_device in data.devices}
        for name, device in devices.items():
            assert device.host == "powerflow" and device.port == 502 and device.server_address == 1
            assert device.read_from_aggregator is False
            assert device.modbus_address_mode == "zero_based"
            expected = sorted(point.name for point in data.device_points[name])
            assert sorted(point.name for point in device.points.native) == expected, name
            # Every point is read by one holding range (ranges split where unserved rows leave gaps).
            assert device.scan_ranges is not None, name
            ranges = device.scan_ranges.holding
            for point in device.points.native:
                assert point.address is not None
                assert any(
                    scan.start_index <= point.address
                    and point.address + point.size <= scan.start_index + scan.count
                    for scan in ranges
                ), f"{name}.{point.name}"

    async def test_standardized_points_match_api_created_devices(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        api_site = await create_site(client, name="API Site")
        for index, seeded in enumerate(await devices_of(client, site)):
            via_api = await create_device(client, api_site.site_id, name=f"api-{index}", type=seeded.type)
            expected = sorted(map(point_shape, await standardized_points(client, via_api)))
            actual = sorted(point_shape(unlinked(point)) for point in await standardized_points(client, seeded))
            assert actual == expected, seeded.name

    async def test_standardized_points_are_linked_to_their_registers(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        devices = {device.name: device for device in await devices_of(client, site)}
        ids = {(name, point.name): point.id for name, device in devices.items() for point in device.points.native}
        links = data.point_links(lambda device, point: ids[(device, point)])
        assert len(links) == 11  # active power x8, SoC x2, the POI meter's reactive power
        for link in links:
            device = devices[link.device_name]
            point = (await standardized_points_by_name(client, site.site_id, device.device_id))[link.point_name]
            assert (point.source_point_id, point.unit, point.scale_factor) == (
                link.link.source_point_id, link.link.unit, link.link.scale_factor
            ), f"{link.device_name}.{link.point_name}"

    async def test_reseeding_keeps_a_link_changed_through_the_api(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        bess = next(device for device in await devices_of(client, site) if device.name == "2bess_1pv-bess1")
        point = (await standardized_points_by_name(client, site.site_id, bess.device_id))["BESS_STATE_OF_CHARGE"]
        response = await client.put(
            link_url(site.site_id, bess.device_id, point.id),
            json=StandardizedPointLinkRequest(source_point_id=point.source_point_id or 0, unit="pct").model_dump(mode="json"),
        )
        assert response.status_code == 200, response.text
        await seed(powerflow_seed_data(POWERFLOW_SITE))
        relinked = (await standardized_points_by_name(client, site.site_id, bess.device_id))["BESS_STATE_OF_CHARGE"]
        assert relinked.unit == "pct"  # the API's change, not the seed's "%"

    async def test_sld_links_resolve(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        response = await client.get(f"/api/sites/{site.site_id}/sld")
        assert response.status_code == 200, response.text
        stored = SiteSldResponse.model_validate(response.json())
        assert sld_link_errors(stored.sld, await devices_of(client, site)) == []
        linked = {node.id for node in stored.sld.nodes if node.device is not None}
        assert {"poi_meter", "bess1", "bess2", "pv1"} <= linked

    async def test_reseeding_adds_nothing(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        before = {device.name: len(device.points.native) for device in await devices_of(client, site)}
        await seed(powerflow_seed_data(POWERFLOW_SITE))
        after = {device.name: len(device.points.native) for device in await devices_of(client, site)}
        assert after == before
        assert len(SITE_LIST.validate_python((await client.get("/api/sites")).json())) == 1

    async def test_coexists_with_the_mock_modbus_site(self, client):
        await seed()
        await seed(powerflow_seed_data(POWERFLOW_SITE))
        sites = SITE_LIST.validate_python((await client.get("/api/sites")).json())
        assert {site.name for site in sites} == {"Alpha Solar Farm", "Powerflow 2BESS 1PV"}
        alpha = await site_named(client, "Alpha Solar Farm")
        assert {device.host for device in await devices_of(client, alpha)} == {"mock-modbus"}

    async def test_pv_array_and_location(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        assert site.coordinates == data.sites[0].coordinates
        assert site.coordinates is not None and site.coordinates.elevation_m is not None
        assert site.timezone == data.sites[0].timezone
        response = await client.get(f"/api/sites/{site.site_id}/pv-arrays")
        assert response.status_code == 200, response.text
        arrays = PV_ARRAY_LIST.validate_python(response.json())
        assert {array.device_name: array.dc_capacity_kw for array in arrays} == {
            name: config.dc_capacity_kw for name, config in data.pv_arrays.items()
        }
        assert all(array.device_type == "PV" for array in arrays)

    async def test_reseeding_keeps_an_edited_pv_array(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        (array,) = PV_ARRAY_LIST.validate_python(
            (await client.get(f"/api/sites/{site.site_id}/pv-arrays")).json()
        )
        edited = data.pv_arrays[array.device_name].model_copy(update={"tilt_deg": 5.0})
        url = f"/api/devices/site/{site.site_id}/devices/{array.device_id}/pv-array"
        assert (await client.put(url, json=edited.model_dump(mode="json"))).status_code == 200
        await seed(data)
        after = PvArrayConfigResponse.model_validate((await client.get(url)).json())
        assert after.tilt_deg == 5.0


async def dashboards_of(client, site: SiteResponse) -> list[SiteDashboardResponse]:
    response = await client.get(f"/api/site-dashboards/site/{site.site_id}")
    assert response.status_code == 200, response.text
    return DASHBOARD_LIST.validate_python(response.json())


class TestDashboards:
    async def test_six_dashboards_the_first_five_ranked_that_fit_the_site(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        dashboards = await dashboards_of(client, await site_named(client, data.sites[0].name))
        assert [(dashboard.name, dashboard.rank, dashboard.position) for dashboard in dashboards] == [
            ("Site Overview", 1, 0), ("BESS Fleet", 2, 1), ("POI & Power Quality", 3, 2),
            ("Daily Patterns", 4, 3), ("Equipment Status", 5, 4), ("Readings Log", None, 5),
        ]
        assert all(dashboard.problems == [] and dashboard.version == 1 for dashboard in dashboards)

    async def test_reseeding_adds_none_and_restores_a_deleted_one_on_a_free_rank(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        site = await site_named(client, data.sites[0].name)
        (overview,) = [dashboard for dashboard in await dashboards_of(client, site) if dashboard.name == "Site Overview"]
        response = await client.delete(f"/api/site-dashboards/site/{site.site_id}/{overview.id}")
        assert response.status_code == 200, response.text

        await seed(powerflow_seed_data(POWERFLOW_SITE))

        dashboards = await dashboards_of(client, site)
        assert [(dashboard.name, dashboard.rank) for dashboard in dashboards] == [
            ("BESS Fleet", 1), ("POI & Power Quality", 2), ("Daily Patterns", 3), ("Equipment Status", 4),
            ("Readings Log", None), ("Site Overview", 5),
        ]
        assert dashboards[-1].problems == []


class TestReplace:
    async def test_replace_deletes_the_site_and_seeds_it_fresh(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data)
        old = await site_named(client, data.sites[0].name)
        extra = await create_device(client, old.site_id, name="added-by-hand")

        await seed(powerflow_seed_data(POWERFLOW_SITE), replace=True)

        new = await site_named(client, data.sites[0].name)
        assert new.site_id != old.site_id
        devices = {device.name: device for device in await devices_of(client, new)}
        assert extra.name not in devices
        assert set(devices) == {seed_device.device.name for seed_device in data.devices}
        for name, device in devices.items():
            assert sorted(point.name for point in device.points.native) == sorted(
                point.name for point in data.device_points[name]
            )
            assert len(device.points.native) <= 15
        assert (await client.get(f"/api/sites/{old.site_id}")).status_code == 404
        stored = SiteSldResponse.model_validate((await client.get(f"/api/sites/{new.site_id}/sld")).json())
        assert sld_link_errors(stored.sld, list(devices.values())) == []

    async def test_replace_on_an_empty_database_just_seeds(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        await seed(data, replace=True)
        assert (await site_named(client, data.sites[0].name)).profile == "powerflow_2bess_1pv"

    async def test_replace_refuses_a_site_powerflow_did_not_seed(self, client):
        data = powerflow_seed_data(POWERFLOW_SITE)
        real = await create_site(client, name=data.sites[0].name, description="A real site")
        with pytest.raises(NotAPowerflowSiteError):
            await seed(data, replace=True)
        assert (await site_named(client, data.sites[0].name)).site_id == real.site_id
