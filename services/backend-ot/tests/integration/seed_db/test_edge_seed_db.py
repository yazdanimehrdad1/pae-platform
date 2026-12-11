"""
Integration tests for the edge-mode dev site (seed_db.py mock-modbus-edge: Site With Edge Box).

Invariants guarded: the site is in edge mode, so the cloud poller skips it; it has the same
mock-modbus devices and NATIVE points as Alpha Solar Farm (which the cloud polls), so the two can be
compared reading for reading; both seeds coexist, and seeding it again adds nothing.
"""

from pydantic import TypeAdapter
from seed_db.seed_db import mock_modbus_edge_seed_data, seed

from schemas.api_models import DeviceWithPoints, SiteResponse

SITE_LIST = TypeAdapter(list[SiteResponse])
DEVICE_LIST = TypeAdapter(list[DeviceWithPoints])


async def site_named(client, name: str) -> SiteResponse:
    sites = SITE_LIST.validate_python((await client.get("/api/sites")).json())
    return next(site for site in sites if site.name == name)


async def native_points_by_device(client, site: SiteResponse) -> dict[str, list[tuple[str, int | None]]]:
    response = await client.get(f"/api/devices/site/{site.site_id}/devices")
    assert response.status_code == 200, response.text
    return {
        device.name: sorted((point.name, point.address) for point in device.points.native)
        for device in DEVICE_LIST.validate_python(response.json())
    }


class TestEdgeSite:
    async def test_edge_mode_with_the_same_devices_as_alpha(self, client):
        await seed()
        await seed(mock_modbus_edge_seed_data())
        edge = await site_named(client, "Site With Edge Box")
        alpha = await site_named(client, "Alpha Solar Farm")
        assert (edge.acquisition_mode, alpha.acquisition_mode) == ("edge", "cloud")
        assert edge.profile is None
        edge_points = await native_points_by_device(client, edge)
        assert edge_points and edge_points == await native_points_by_device(client, alpha)

    async def test_reseeding_adds_nothing(self, client):
        await seed(mock_modbus_edge_seed_data())
        edge = await site_named(client, "Site With Edge Box")
        before = await native_points_by_device(client, edge)
        await seed(mock_modbus_edge_seed_data())
        assert await native_points_by_device(client, edge) == before
        assert len(SITE_LIST.validate_python((await client.get("/api/sites")).json())) == 1
