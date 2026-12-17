"""The load forecast endpoints and AI tool, end to end over fakes.

Invariant guarded: only an admin chooses or deletes a site's source; a bad point is 404, a
non-power point 422; the series serializes what the service stored (kW, convention, method);
site access is enforced (403); nothing stored is 404; the AI tool reads the stored forecast.
"""

from datetime import UTC, datetime, timedelta
from typing import cast

import httpx
from doubles.fakes import ScriptedLLMClient, make_ctx, make_settings
from doubles.load_forecast import (
    LOAD_DEVICE_ID,
    LOAD_POINT_ID,
    LOAD_SITE_ID,
    NOT_POWER_POINT_ID,
)
from doubles.services import build_test_services

from intelli_gateway.app import create_app
from intelli_gateway.schemas.api_models.load_forecast import (
    LoadForecastResponse,
    LoadRefreshResponse,
    LoadSourceResponse,
)
from intelli_gateway.schemas.load_forecast import INTERVAL_CONVENTION, UNITS
from intelli_gateway.tools.load_forecast_tools import build_load_forecast_tools
from intelli_gateway.tools.local_provider import LocalToolProvider

NOW = datetime(2026, 6, 15, 10, 7, tzinfo=UTC)
ADMIN = {"X-Roles": "site_admin", "X-User-Id": "7"}
BASE = f"/api/v1/sites/{LOAD_SITE_ID}/load-forecast"
SOURCE = {"device_id": LOAD_DEVICE_ID, "point_id": LOAD_POINT_ID}


def fixed_now() -> datetime:
    return NOW


def make_client() -> httpx.AsyncClient:
    settings = make_settings(ANTHROPIC_API_KEY="test-key", AUTH_DEV_HEADERS="true")
    services = build_test_services(settings, llm=ScriptedLLMClient(), clock=fixed_now)
    app = create_app(settings, services)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


class TestSource:
    async def test_admin_sets_reads_and_deletes(self) -> None:
        async with make_client() as client:
            put = await client.put(f"{BASE}/source", json=SOURCE, headers=ADMIN)
            got = await client.get(f"{BASE}/source")
            deleted = await client.delete(f"{BASE}/source", headers=ADMIN)
            gone = await client.get(f"{BASE}/source")
        assert put.status_code == 200, put.text
        source = LoadSourceResponse.model_validate(got.json())
        assert (source.device_id, source.point_id, source.updated_by) == (
            LOAD_DEVICE_ID,
            LOAD_POINT_ID,
            "7",
        )
        assert deleted.status_code == 204
        assert gone.status_code == 404

    async def test_needs_admin(self) -> None:
        async with make_client() as client:
            put = await client.put(f"{BASE}/source", json=SOURCE)
            delete = await client.delete(f"{BASE}/source")
        assert put.status_code == 403 and delete.status_code == 403

    async def test_bad_points(self) -> None:
        async with make_client() as client:
            missing = await client.put(
                f"{BASE}/source", json={**SOURCE, "point_id": 999}, headers=ADMIN
            )
            volts = await client.put(
                f"{BASE}/source", json={**SOURCE, "point_id": NOT_POWER_POINT_ID}, headers=ADMIN
            )
        assert missing.status_code == 404
        assert volts.status_code == 422

    async def test_site_access(self) -> None:
        async with make_client() as client:
            response = await client.get(f"{BASE}/source", headers={"X-Site-Ids": "2"})
        assert response.status_code == 403


class TestSeries:
    async def test_series_after_choosing_a_source(self) -> None:
        start = NOW.replace(minute=0) + timedelta(hours=1)
        params = {"start": start.isoformat(), "end": (start + timedelta(hours=2)).isoformat()}
        async with make_client() as client:
            await client.put(f"{BASE}/source", json=SOURCE, headers=ADMIN)
            response = await client.get(f"{BASE}/series", params=params)
        assert response.status_code == 200, response.text
        body = LoadForecastResponse.model_validate(response.json())
        assert body.method == "similar_day"
        assert body.units == UNITS and body.interval_convention == INTERVAL_CONVENTION
        assert len(body.intervals) == 8
        assert {interval.load_kw for interval in body.intervals} == {300.0}

    async def test_nothing_stored_is_404(self) -> None:
        params = {"start": NOW.isoformat(), "end": (NOW + timedelta(hours=1)).isoformat()}
        async with make_client() as client:
            response = await client.get(f"{BASE}/series", params=params)
        assert response.status_code == 404

    async def test_reversed_window_is_422(self) -> None:
        params = {"start": NOW.isoformat(), "end": (NOW - timedelta(hours=1)).isoformat()}
        async with make_client() as client:
            response = await client.get(f"{BASE}/series", params=params)
        assert response.status_code == 422


class TestRefresh:
    async def test_admin_refreshes_every_site_with_a_source(self) -> None:
        async with make_client() as client:
            await client.put(f"{BASE}/source", json=SOURCE, headers=ADMIN)
            response = await client.post(
                "/api/v1/load-forecast/refresh", headers={**ADMIN, "X-Roles": "super_admin"}
            )
            every_site_as_admin = await client.post("/api/v1/load-forecast/refresh", headers=ADMIN)
            denied = await client.post("/api/v1/load-forecast/refresh")
        assert response.status_code == 200, response.text
        (site,) = LoadRefreshResponse.model_validate(response.json()).sites
        assert site.site_id == LOAD_SITE_ID and site.ok
        assert denied.status_code == 403
        assert every_site_as_admin.status_code == 403


class TestTool:
    async def test_tool_reads_the_stored_forecast(self) -> None:
        settings = make_settings(ANTHROPIC_API_KEY="test-key", AUTH_DEV_HEADERS="true")
        services = build_test_services(settings, llm=ScriptedLLMClient(), clock=fixed_now)
        provider = LocalToolProvider(
            build_load_forecast_tools(services.load_forecast, fixed_now), max_output_chars=20_000
        )
        ctx = make_ctx(site_id=LOAD_SITE_ID)
        missing = await provider.call_tool("get_load_forecast", {}, ctx)
        assert missing.is_error
        await services.load_forecast.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        result = await provider.call_tool("get_load_forecast", {"hours": 3}, ctx)
        assert not result.is_error, result.content
        content = cast(dict[str, object], result.content)
        rows = cast(list[dict[str, object]], content["hourly"])
        assert [row["load_kw"] for row in rows] == [300.0, 300.0, 300.0]  # 10:00-13:00
