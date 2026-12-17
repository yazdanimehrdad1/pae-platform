"""Integration tests for the live register stream and its sessions (/api/modbus-live-stream-*).

Guards: a stream only reads a Modbus endpoint registered on the site it names (403 otherwise, so
the cloud can't be pointed at arbitrary hosts), on a site the caller can access, with live_stream
permission; a session belongs to its site: only callers of that site list, stop, resume, delete or
snapshot it, and delete-all only removes those; stop and resume are POST (no state change on GET).
"""

from httpx import AsyncClient

from helpers.live_stream_raw_registers.redis_history import LiveStreamHistoryStore
from helpers.live_stream_raw_registers.targets import site_stream_endpoints
from integration.factories import create_device, create_site
from schemas.api_models import CloudLinkUpsertRequest
from schemas.api_models.live_stream_raw_registers import (
    LiveStreamDeleteAllSessionsResponse,
    LiveStreamRawRegistersParams,
    LiveStreamSessionsResponse,
)
from schemas.api_models.live_stream_register_snapshot import LiveStreamRegisterSnapshotResponse
from schemas.internal_models import ModbusEndpoint
from schemas.tests_models import ApiErrorResponse

BASE = "/api/modbus-live-stream-raw-registers"
SNAPSHOT = "/api/modbus-live-stream-register-snapshot/registers"


def stream_params(site_id: int, host: str = "10.0.0.10", port: int = 502, **overrides: object) -> LiveStreamRawRegistersParams:
    return LiveStreamRawRegistersParams.model_validate(
        {"site_id": site_id, "host": host, "port": port, "start_address": 0, "end_address": 1} | overrides
    )


async def two_sites(client: AsyncClient) -> tuple[int, int]:
    first = await create_site(client, name="First")
    second = await create_site(client, name="Second")
    for site in (first, second):
        await create_device(client, site.site_id)  # 10.0.0.10:502
    return first.site_id, second.site_id


async def store_session(session_id: str, params: LiveStreamRawRegistersParams) -> None:
    await LiveStreamHistoryStore().store_session_params(session_id, params)


class TestStartTarget:
    async def test_an_unregistered_host_is_403(self, client):
        first, _ = await two_sites(client)
        for host, port in (("169.254.169.254", 80), ("10.0.0.10", 503), ("10.0.0.11", 502)):
            response = await client.post(f"{BASE}/stream", json=stream_params(first, host, port).model_dump(mode="json"))
            assert response.status_code == 403, (host, port)
            assert ApiErrorResponse.model_validate(response.json()).detail.error == "ForbiddenError"

    async def test_a_site_the_caller_cant_access_is_403_and_an_unknown_site_404(self, client, client_for):
        first, second = await two_sites(client)
        async with client_for("engineer", site_ids=[first]) as engineer:
            response = await engineer.post(f"{BASE}/stream", json=stream_params(second).model_dump(mode="json"))
            assert response.status_code == 403
        response = await client.post(f"{BASE}/stream", json=stream_params(999999).model_dump(mode="json"))
        assert response.status_code == 404

    async def test_the_service_account_cannot_stream(self, client, client_for):
        first, _ = await two_sites(client)
        async with client_for("service") as service:
            response = await service.post(f"{BASE}/stream", json=stream_params(first).model_dump(mode="json"))
        assert response.status_code == 403

    async def test_the_devices_and_their_aggregator_are_the_targets(self, client):
        first, _ = await two_sites(client)
        await create_device(client, first, name="via-aggregator", host="10.0.0.20", read_from_aggregator=True)
        link = CloudLinkUpsertRequest(aggregator_host="10.8.0.12", aggregator_port=1502, link_type="vpn")
        await client.put(f"/api/cloud-links/site/{first}", json=link.model_dump(mode="json"))
        assert await site_stream_endpoints(first) == {
            ModbusEndpoint(host="10.0.0.10", port=502),
            ModbusEndpoint(host="10.0.0.20", port=502),
            ModbusEndpoint(host="10.8.0.12", port=1502),
        }

    async def test_a_registered_device_streams(self, client):
        site = await create_site(client)
        # Port 1 on the loopback refuses at once: the stream reports errors, then ends.
        await create_device(client, site.site_id, host="127.0.0.1", port=1, timeout=1)
        params = stream_params(site.site_id, "127.0.0.1", 1, duration=1, interval=0.5)
        response = await client.post(f"{BASE}/stream", json=params.model_dump(mode="json"))
        assert response.status_code == 200, response.text
        assert "event: connected" in response.text and "event: done" in response.text
        sessions = LiveStreamSessionsResponse.model_validate((await client.get(f"{BASE}/sessions")).json())
        assert [session.site_id for session in sessions.sessions] == [site.site_id]


class TestSessionsBelongToTheirSite:
    async def test_the_list_holds_only_accessible_sites(self, client, client_for):
        first, second = await two_sites(client)
        await store_session("s-first", stream_params(first))
        await store_session("s-second", stream_params(second))
        async with client_for("engineer", site_ids=[first]) as engineer:
            sessions = LiveStreamSessionsResponse.model_validate((await engineer.get(f"{BASE}/sessions")).json())
        assert [(session.session_id, session.site_id) for session in sessions.sessions] == [("s-first", first)]
        everything = LiveStreamSessionsResponse.model_validate((await client.get(f"{BASE}/sessions")).json())
        assert {session.session_id for session in everything.sessions} == {"s-first", "s-second"}

    async def test_another_sites_session_is_403_everywhere(self, client, client_for):
        first, second = await two_sites(client)
        await store_session("s-second", stream_params(second))
        async with client_for("engineer", site_ids=[first]) as engineer:
            assert (await engineer.post(f"{BASE}/stream/s-second/stop")).status_code == 403
            assert (await engineer.post(f"{BASE}/stream/s-second/resume")).status_code == 403
            assert (await engineer.delete(f"{BASE}/stream/s-second")).status_code == 403
            assert (await engineer.get(SNAPSHOT, params={"session_id": "s-second"})).status_code == 403
        assert (await client.get(SNAPSHOT, params={"session_id": "s-second"})).status_code == 200

    async def test_own_session_snapshot_stop_and_delete(self, client, client_for):
        first, _ = await two_sites(client)
        await store_session("s-first", stream_params(first))
        async with client_for("engineer", site_ids=[first]) as engineer:
            snapshot = await engineer.get(SNAPSHOT, params={"session_id": "s-first"})
            assert LiveStreamRegisterSnapshotResponse.model_validate(snapshot.json()).registers == []
            assert (await engineer.post(f"{BASE}/stream/s-first/stop")).status_code == 404  # not running
            assert (await engineer.delete(f"{BASE}/stream/s-first")).status_code == 200
            assert (await engineer.get(SNAPSHOT, params={"session_id": "s-first"})).status_code == 404

    async def test_unknown_sessions_are_404(self, client):
        assert (await client.post(f"{BASE}/stream/nope/stop")).status_code == 404
        assert (await client.post(f"{BASE}/stream/nope/resume")).status_code == 404

    async def test_stop_and_resume_are_post_only(self, client):
        assert (await client.get(f"{BASE}/stream/nope/stop")).status_code == 405
        assert (await client.get(f"{BASE}/stream/nope/resume")).status_code == 405

    async def test_delete_all_removes_only_the_callers_sessions(self, client, client_for):
        first, second = await two_sites(client)
        await store_session("s-first", stream_params(first))
        await store_session("s-second", stream_params(second))
        async with client_for("engineer", site_ids=[first]) as engineer:
            response = await engineer.delete(f"{BASE}/sessions")
        deleted = LiveStreamDeleteAllSessionsResponse.model_validate(response.json())
        assert deleted.deleted_sessions == ["s-first"]
        remaining = LiveStreamSessionsResponse.model_validate((await client.get(f"{BASE}/sessions")).json())
        assert [session.session_id for session in remaining.sessions] == ["s-second"]

    async def test_deleting_is_audited_with_the_site(self, client, db):
        first, _ = await two_sites(client)
        await store_session("s-first", stream_params(first))
        await client.delete(f"{BASE}/stream/s-first")
        row = await db.fetchrow("SELECT route, site_id FROM audit_events ORDER BY id DESC LIMIT 1")
        assert (row["route"], row["site_id"]) == (f"{BASE}/stream/{{session_id}}", first)
