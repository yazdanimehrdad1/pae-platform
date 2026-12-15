"""
Integration tests for the RICU seed (seed_db.py ricu).

Invariants guarded: the site is seeded in cloud mode with its vpn cloud link to the RTAC; the
flywheel is the only device read directly; every standardized link points at the NATIVE point of
the same device the seed names; seeding again adds nothing; and a cloud link changed through the
API survives a re-seed.
"""

from pydantic import TypeAdapter
from seed_db.ricu_seed import RICU_DEVICES
from seed_db.seed_db import ricu_seed_data, seed

from schemas.api_models import (
    CloudLinkResponse,
    CloudLinkUpsertRequest,
    DeviceWithPoints,
    SiteResponse,
)

SITE_LIST = TypeAdapter(list[SiteResponse])
DEVICE_LIST = TypeAdapter(list[DeviceWithPoints])


async def ricu_site(client) -> SiteResponse:
    sites = SITE_LIST.validate_python((await client.get("/api/sites")).json())
    return next(site for site in sites if site.name == "RICU")


async def ricu_devices(client, site: SiteResponse) -> list[DeviceWithPoints]:
    response = await client.get(f"/api/devices/site/{site.site_id}/devices")
    assert response.status_code == 200, response.text
    return DEVICE_LIST.validate_python(response.json())


async def cloud_link(client, site: SiteResponse) -> CloudLinkResponse:
    response = await client.get(f"/api/cloud-links/site/{site.site_id}")
    assert response.status_code == 200, response.text
    return CloudLinkResponse.model_validate(response.json())


class TestRicuSeed:
    async def test_site_link_and_devices(self, client):
        await seed(ricu_seed_data())
        site = await ricu_site(client)
        assert site.acquisition_mode == "cloud"
        link = await cloud_link(client, site)
        assert (link.aggregator_host, link.aggregator_port, link.link_type) == (
            "192.168.168.201",
            502,
            "vpn",
        )

        devices = await ricu_devices(client, site)
        assert len(devices) == 15
        direct = [device for device in devices if not device.read_from_aggregator]
        assert [(device.name, device.host) for device in direct] == [
            ("Flywheel", "192.168.168.226")
        ]
        assert sum(len(device.points.native) for device in devices) == 316

    async def test_links_point_at_the_named_native_points(self, client):
        await seed(ricu_seed_data())
        devices = {
            device.name: device for device in await ricu_devices(client, await ricu_site(client))
        }
        for ricu_device in RICU_DEVICES:
            device = devices[ricu_device.name]
            native_ids = {point.name: point.id for point in device.points.native}
            for standardized_name, (source_name, _unit) in ricu_device.links.items():
                standardized = next(
                    point for point in device.points.standardized if point.name == standardized_name
                )
                assert standardized.source_point_id == native_ids[source_name], (
                    device.name,
                    standardized_name,
                )

    async def test_reseeding_adds_nothing_and_keeps_an_edited_link(self, client):
        await seed(ricu_seed_data())
        site = await ricu_site(client)
        before = await ricu_devices(client, site)
        edited = CloudLinkUpsertRequest(
            aggregator_host="10.0.0.5", aggregator_port=1502, link_type="vpn"
        )
        response = await client.put(
            f"/api/cloud-links/site/{site.site_id}", json=edited.model_dump(mode="json")
        )
        assert response.status_code == 200, response.text

        await seed(ricu_seed_data())
        after = await ricu_devices(client, site)
        assert [(device.name, len(device.points.native)) for device in after] == [
            (device.name, len(device.points.native)) for device in before
        ]
        link = await cloud_link(client, site)
        assert (link.aggregator_host, link.aggregator_port) == ("10.0.0.5", 1502)
