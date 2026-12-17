"""Integration tests for /api/cloud-links (a cloud-mode site's aggregator address).

Guards: a site has at most one link, created or replaced by PUT; GET/DELETE on a site without one
is 404 (it uses the default aggregator); an allow_list link needs the client's accepted risk (422);
an unknown site is 404; deleting the site deletes its link; and the cloud's reachability probes
read the site's aggregator at its link's address.
"""

from integration.factories import create_device, create_site
from schemas.api_models import CloudLinkResponse, CloudLinkUpsertRequest, DeviceHealthStatus

VPN_LINK = CloudLinkUpsertRequest(aggregator_host="10.8.0.12", aggregator_port=1502, link_type="vpn")


def body(link: CloudLinkUpsertRequest) -> dict[str, object]:
    return link.model_dump(mode="json")


class TestCloudLinkCrud:
    async def test_put_creates_then_get_reads_it(self, client):
        site = await create_site(client)

        response = await client.put(f"/api/cloud-links/site/{site.site_id}", json=body(VPN_LINK))
        assert response.status_code == 200
        created = CloudLinkResponse.model_validate(response.json())
        assert (created.site_id, created.aggregator_host, created.aggregator_port, created.link_type) == (
            site.site_id, "10.8.0.12", 1502, "vpn",
        )

        fetched = CloudLinkResponse.model_validate(
            (await client.get(f"/api/cloud-links/site/{site.site_id}")).json()
        )
        assert fetched == created

    async def test_put_again_replaces_it(self, client):
        site = await create_site(client)
        await client.put(f"/api/cloud-links/site/{site.site_id}", json=body(VPN_LINK))

        allow_list = CloudLinkUpsertRequest(
            aggregator_host="203.0.113.7", link_type="allow_list", allow_list_risk_accepted=True
        )
        response = await client.put(f"/api/cloud-links/site/{site.site_id}", json=body(allow_list))
        assert response.status_code == 200
        replaced = CloudLinkResponse.model_validate(response.json())
        assert (replaced.aggregator_host, replaced.aggregator_port, replaced.link_type) == ("203.0.113.7", 502, "allow_list")
        assert replaced.allow_list_risk_accepted is True

    async def test_a_site_without_a_link_is_404(self, client):
        site = await create_site(client)
        assert (await client.get(f"/api/cloud-links/site/{site.site_id}")).status_code == 404
        assert (await client.delete(f"/api/cloud-links/site/{site.site_id}")).status_code == 404

    async def test_delete_returns_it_and_the_site_goes_back_to_the_default(self, client):
        site = await create_site(client)
        await client.put(f"/api/cloud-links/site/{site.site_id}", json=body(VPN_LINK))

        response = await client.delete(f"/api/cloud-links/site/{site.site_id}")
        assert response.status_code == 200
        assert CloudLinkResponse.model_validate(response.json()).aggregator_host == "10.8.0.12"
        assert (await client.get(f"/api/cloud-links/site/{site.site_id}")).status_code == 404

    async def test_unknown_site_is_404(self, client):
        assert (await client.get("/api/cloud-links/site/9999")).status_code == 404
        assert (await client.put("/api/cloud-links/site/9999", json=body(VPN_LINK))).status_code == 404

    async def test_hard_deleting_the_site_deletes_its_link(self, client, db):
        site = await create_site(client)
        await client.put(f"/api/cloud-links/site/{site.site_id}", json=body(VPN_LINK))

        response = await client.delete(f"/api/sites/{site.site_id}?mode=hard&confirm=true")
        assert response.status_code == 200
        assert await db.fetchval("SELECT count(*) FROM cloud_poll_links") == 0


class TestCloudLinkValidation:
    async def test_allow_list_without_accepted_risk_is_422(self, client):
        site = await create_site(client)
        valid = body(VPN_LINK)
        response = await client.put(
            f"/api/cloud-links/site/{site.site_id}", json=valid | {"link_type": "allow_list"}
        )
        assert response.status_code == 422

    async def test_blank_host_bad_port_and_unknown_type_are_422(self, client):
        site = await create_site(client)
        valid = body(VPN_LINK)
        for bad in ({"aggregator_host": "   "}, {"aggregator_port": 0}, {"aggregator_port": 70000}, {"link_type": "wifi"}):
            response = await client.put(f"/api/cloud-links/site/{site.site_id}", json=valid | bad)
            assert response.status_code == 422, bad

    async def test_loopback_link_local_and_metadata_hosts_are_422(self, client):
        site = await create_site(client)
        valid = body(VPN_LINK)
        for host in ("127.0.0.1", "localhost", "169.254.169.254", "metadata.google.internal", "0.0.0.0", "::1"):
            response = await client.put(f"/api/cloud-links/site/{site.site_id}", json=valid | {"aggregator_host": host})
            assert response.status_code == 422, host

    async def test_an_engineer_cannot_change_a_link(self, client, client_for):
        site = await create_site(client)
        async with client_for("engineer", site_ids=[site.site_id]) as engineer:
            response = await engineer.put(f"/api/cloud-links/site/{site.site_id}", json=body(VPN_LINK))
            assert response.status_code == 403
            assert (await engineer.get(f"/api/cloud-links/site/{site.site_id}")).status_code == 404


class TestProbesUseTheLink:
    async def test_an_aggregator_device_is_probed_at_the_link_address(self, client):
        site = await create_site(client)
        # A .invalid name never resolves (a loopback aggregator is refused), so the probe fails at once.
        link = CloudLinkUpsertRequest(aggregator_host="aggregator.invalid", aggregator_port=1, link_type="vpn")
        await client.put(f"/api/cloud-links/site/{site.site_id}", json=body(link))
        device = await create_device(client, site.site_id, host="127.0.0.2", port=2, timeout=1, read_from_aggregator=True)

        response = await client.get(f"/api/healthz/site/{site.site_id}/device/{device.device_id}")
        assert response.status_code == 200
        health = DeviceHealthStatus.model_validate(response.json())
        assert (health.aggregator.host, health.aggregator.port) == ("aggregator.invalid", 1)
        assert (health.host, health.port) == ("aggregator.invalid", 1)
        assert health.reachable is False
