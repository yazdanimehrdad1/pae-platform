"""
Integration tests for the health endpoints that don't need a Modbus server.

/healthz must stay unauthenticated and dependency-free (Docker HEALTHCHECK and health probes
hit it), and nginx serves it without a login, so its body carries no configuration (no
aggregator host/port). /readyz must report real connectivity. /db_health, /redis_health and
/cache/* were removed: nothing may expose them again. The Modbus probes
(/health_modbus_client and a *reachable* device) wait for the mock Modbus server; an
unreachable device is covered here because it needs no server. An edge-mode site is never probed
from the cloud: both probes answer 409.
"""

import pytest

from config import settings
from integration.factories import create_device, create_site
from schemas.api_models import (
    DeviceHealthStatus,
    LivenessResponse,
    SiteDevicesHealthResponse,
    SiteUpdateRequest,
)
from schemas.tests_models import ApiErrorResponse, ReadinessChecks, ReadinessResponse


class TestLivenessAndReadiness:
    async def test_healthz_is_ok(self, client):
        response = await client.get("/api/healthz")
        assert response.status_code == 200
        assert LivenessResponse.model_validate(response.json()).ok is True

    async def test_healthz_exposes_no_configuration(self, client):
        body = (await client.get("/api/healthz")).json()
        assert set(body) == {"ok", "detail"}

    async def test_readyz_reports_db_and_redis(self, client):
        response = await client.get("/api/readyz")
        assert response.status_code == 200
        assert ReadinessResponse.model_validate(response.json()) == ReadinessResponse(
            ready=True, checks=ReadinessChecks(database=True, redis=True, scheduler=True)
        )


class TestRemovedEndpoints:
    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("GET", "/api/db_health"),
            ("GET", "/api/redis_health"),
            ("GET", "/api/cache/health"),
            ("GET", "/api/cache/keys"),
            ("POST", "/api/cache/set"),
            ("DELETE", "/api/cache/clear"),
        ],
    )
    async def test_is_gone(self, client, method: str, path: str):
        response = await client.request(method, path)
        assert response.status_code in (404, 405)


class TestDeviceReachability:
    async def test_unreachable_device_is_reported(self, client):
        site = await create_site(client)
        # Port 1 on localhost refuses immediately; read_from_aggregator=False probes it directly.
        device = await create_device(client, site.site_id, host="127.0.0.1", port=1, timeout=1)

        response = await client.get(f"/api/healthz/site/{site.site_id}/device/{device.device_id}")
        assert response.status_code == 200
        device_health = DeviceHealthStatus.model_validate(response.json())
        assert device_health.reachable is False
        assert device_health.error
        # Both targets are probed; the direct device's own probe is the one reported on top.
        assert (device_health.device.host, device_health.device.port) == ("127.0.0.1", 1)
        assert device_health.device.reachable is False
        assert (device_health.aggregator.host, device_health.aggregator.port) == (
            settings.modbus_host,
            settings.modbus_port,
        )
        assert (device_health.host, device_health.port) == ("127.0.0.1", 1)

        site_health = SiteDevicesHealthResponse.model_validate(
            (await client.get(f"/api/healthz/site/{site.site_id}")).json()
        )
        assert site_health.total == 1
        assert site_health.unreachable == 1

    async def test_aggregator_device_reports_the_aggregator_path(self, client):
        site = await create_site(client)
        device = await create_device(
            client, site.site_id, host="127.0.0.1", port=1, timeout=1, read_from_aggregator=True
        )

        response = await client.get(f"/api/healthz/site/{site.site_id}/device/{device.device_id}")
        assert response.status_code == 200
        device_health = DeviceHealthStatus.model_validate(response.json())
        assert device_health.read_from_aggregator is True
        assert (device_health.host, device_health.port) == (
            settings.modbus_host,
            settings.modbus_port,
        )
        assert device_health.reachable == device_health.aggregator.reachable
        assert (device_health.device.host, device_health.device.port) == ("127.0.0.1", 1)
        assert device_health.device.reachable is False

    async def test_unknown_device_is_404(self, client):
        site = await create_site(client)
        response = await client.get(f"/api/healthz/site/{site.site_id}/device/9999")
        assert response.status_code == 404


class TestEdgeSitesAreNotProbed:
    """An edge site's devices are read on site, so the cloud's probes refuse it instead of
    reporting every device unreachable."""

    async def test_site_probe_is_409(self, client):
        site = await create_site(client, acquisition_mode="edge")
        await create_device(client, site.site_id, host="127.0.0.1", port=1, timeout=1)

        response = await client.get(f"/api/healthz/site/{site.site_id}")
        assert response.status_code == 409
        detail = ApiErrorResponse.model_validate(response.json()).detail
        assert isinstance(detail, str) and "edge" in detail

    async def test_device_probe_is_409(self, client):
        site = await create_site(client, acquisition_mode="edge")
        device = await create_device(client, site.site_id, host="127.0.0.1", port=1, timeout=1)

        response = await client.get(f"/api/healthz/site/{site.site_id}/device/{device.device_id}")
        assert response.status_code == 409

    async def test_back_in_cloud_mode_it_is_probed_again(self, client):
        site = await create_site(client, acquisition_mode="edge")
        await create_device(client, site.site_id, host="127.0.0.1", port=1, timeout=1)
        body = SiteUpdateRequest(acquisition_mode="cloud").model_dump(mode="json", exclude_unset=True)
        assert (await client.put(f"/api/sites/{site.site_id}", json=body)).status_code == 200

        response = await client.get(f"/api/healthz/site/{site.site_id}")
        assert response.status_code == 200
        assert SiteDevicesHealthResponse.model_validate(response.json()).total == 1
