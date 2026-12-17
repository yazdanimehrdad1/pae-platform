"""Integration tests for edge muxes: pairing (/api/edge-muxes) and the box's calls (/api/edge).

Guards: only an edge-mode site can be paired, once; the token is shown once and only its hash is kept;
the box needs its token (401) and its site in edge mode (409); the poll plan lists the site's polled
NATIVE points with a fingerprint that moves on every change to them, even by raw SQL (triggers), and
on pairing settings, but not on what the box reports; uploads store only points the plan still lists,
through the same table as the cloud poller, and storing one again changes nothing.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from pydantic import TypeAdapter

from integration.factories import create_device, create_site, point_request, upsert_points
from schemas.api_models import (
    DevicePointResponse,
    DeviceUpdate,
    DeviceWithPoints,
    SiteResponse,
    SiteUpdateRequest,
)
from schemas.edge import (
    EdgeDeviceBatch,
    EdgeDeviceStatus,
    EdgeFingerprintResponse,
    EdgeMuxResponse,
    EdgeMuxSettings,
    EdgeMuxTokenResponse,
    EdgePointValue,
    EdgePollPlan,
    EdgeReadingsResult,
    EdgeReadingsUpload,
    EdgeStatusReport,
    EdgeStatusResult,
)

BOX = EdgeMuxSettings(name="box-001", aggregator_host="192.168.1.10", aggregator_port=1502)
READ_AT = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "X-Edge-Mux-Version": "0.1.0"}


async def edge_site(
    client: AsyncClient,
) -> tuple[SiteResponse, DeviceWithPoints, list[DevicePointResponse]]:
    site = await create_site(client, acquisition_mode="edge")
    device = await create_device(client, site.site_id)
    points = await upsert_points(
        client,
        site.site_id,
        device.device_id,
        [
            point_request(name="active_power", address=100),
            point_request(name="voltage", address=102),
        ],
    )
    return site, device, points


async def pair(client: AsyncClient, site_id: int) -> EdgeMuxTokenResponse:
    response = await client.post(
        f"/api/edge-muxes/site/{site_id}", json=BOX.model_dump(mode="json")
    )
    assert response.status_code == 201, response.text
    return EdgeMuxTokenResponse.model_validate(response.json())


async def into_the_next_second() -> None:
    """The fingerprint's time is to the second: an edit must land in a later second to move it."""
    now = datetime.now(UTC)
    await asyncio.sleep(1 - now.microsecond / 1_000_000 + 0.01)


async def fingerprint(client: AsyncClient, token: str) -> str:
    response = await client.get("/api/edge/poll-plan/fingerprint", headers=auth(token))
    assert response.status_code == 200, response.text
    return EdgeFingerprintResponse.model_validate(response.json()).fingerprint


def upload(
    device_id: int, values: list[tuple[int, float | None]], at: datetime = READ_AT
) -> dict[str, object]:
    return EdgeReadingsUpload(
        fingerprint="box-plan",
        queue_depth=4,
        batches=[
            EdgeDeviceBatch(
                device_id=device_id,
                timestamp=at,
                readings=[
                    EdgePointValue(device_point_id=point_id, value=value)
                    for point_id, value in values
                ],
            )
        ],
    ).model_dump(mode="json")


class TestPairing:
    async def test_pair_shows_the_token_once_and_stores_only_its_hash(self, client, db):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        assert paired.token.startswith(paired.mux.token_prefix)
        assert (paired.mux.name, paired.mux.aggregator_host, paired.mux.aggregator_port) == (
            "box-001",
            "192.168.1.10",
            1502,
        )
        assert paired.mux.last_seen_at is None

        stored_hash = await db.fetchval(
            "SELECT token_hash FROM edge_muxes WHERE site_id = $1", site.site_id
        )
        assert stored_hash != paired.token and len(stored_hash) == 64
        fetched = (await client.get(f"/api/edge-muxes/site/{site.site_id}")).text
        assert paired.token not in fetched

    async def test_cloud_site_cannot_be_paired(self, client):
        site = await create_site(client)
        response = await client.post(
            f"/api/edge-muxes/site/{site.site_id}", json=BOX.model_dump(mode="json")
        )
        assert response.status_code == 409

    async def test_second_pairing_is_409(self, client):
        site, _, _ = await edge_site(client)
        await pair(client, site.site_id)
        response = await client.post(
            f"/api/edge-muxes/site/{site.site_id}", json=BOX.model_dump(mode="json")
        )
        assert response.status_code == 409

    async def test_unknown_site_and_unpaired_site_are_404(self, client):
        assert (
            await client.post("/api/edge-muxes/site/9999", json=BOX.model_dump(mode="json"))
        ).status_code == 404
        site, _, _ = await edge_site(client)
        for method in ("get", "delete"):
            assert (
                await getattr(client, method)(f"/api/edge-muxes/site/{site.site_id}")
            ).status_code == 404
        assert (await client.post(f"/api/edge-muxes/site/{site.site_id}/token")).status_code == 404

    async def test_blank_name_is_422(self, client):
        site, _, _ = await edge_site(client)
        response = await client.post(
            f"/api/edge-muxes/site/{site.site_id}",
            json=BOX.model_dump(mode="json") | {"name": "  "},
        )
        assert response.status_code == 422

    async def test_list_holds_the_pairing(self, client):
        site, _, _ = await edge_site(client)
        await pair(client, site.site_id)
        listed = [
            EdgeMuxResponse.model_validate(item)
            for item in (await client.get("/api/edge-muxes")).json()
        ]
        assert [mux.site_id for mux in listed] == [site.site_id]

    async def test_hard_deleting_the_site_deletes_the_pairing(self, client, db):
        site = await create_site(
            client, acquisition_mode="edge"
        )  # a site with devices can't be hard-deleted
        await pair(client, site.site_id)
        assert (
            await client.delete(f"/api/sites/{site.site_id}?mode=hard&confirm=true")
        ).status_code == 200
        assert await db.fetchval("SELECT count(*) FROM edge_muxes") == 0


class TestBoxAuth:
    async def test_no_token_or_unknown_token_is_401(self, client):
        assert (await client.get("/api/edge/poll-plan")).status_code == 401
        assert (
            await client.get("/api/edge/poll-plan", headers=auth("pae_edge_nope"))
        ).status_code == 401

    async def test_site_back_in_cloud_mode_is_409(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.put(
            f"/api/sites/{site.site_id}",
            json=SiteUpdateRequest(acquisition_mode="cloud").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert (
            await client.get("/api/edge/poll-plan", headers=auth(paired.token))
        ).status_code == 409

    async def test_replacing_the_token_retires_the_old_one(self, client):
        site, _, _ = await edge_site(client)
        old = await pair(client, site.site_id)
        response = await client.post(f"/api/edge-muxes/site/{site.site_id}/token")
        assert response.status_code == 200
        new = EdgeMuxTokenResponse.model_validate(response.json())
        assert (await client.get("/api/edge/poll-plan", headers=auth(old.token))).status_code == 401
        assert (await client.get("/api/edge/poll-plan", headers=auth(new.token))).status_code == 200

    async def test_unpairing_retires_the_token(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        assert (await client.delete(f"/api/edge-muxes/site/{site.site_id}")).status_code == 200
        assert (
            await client.get("/api/edge/poll-plan", headers=auth(paired.token))
        ).status_code == 401


class TestPollPlan:
    async def test_plan_lists_native_points_at_the_aggregator(self, client):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.put(
            f"/api/devices/site/{site.site_id}/devices/{device.device_id}",
            json=DeviceUpdate(read_from_aggregator=True).model_dump(
                mode="json", exclude_unset=True
            ),
        )

        response = await client.get("/api/edge/poll-plan", headers=auth(paired.token))
        assert response.status_code == 200, response.text
        plan = EdgePollPlan.model_validate(response.json())
        (planned,) = plan.devices
        assert (planned.device_id, planned.host, planned.port) == (
            device.device_id,
            "192.168.1.10",
            1502,
        )
        assert sorted(p.device_point_id for p in planned.points) == sorted(p.id for p in points)
        assert plan.fingerprint.startswith("2@")
        assert plan.fingerprint == await fingerprint(client, paired.token)

    async def test_plan_check_is_recorded_as_contact(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        plan = EdgePollPlan.model_validate(
            (await client.get("/api/edge/poll-plan", headers=auth(paired.token))).json()
        )
        status = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert status.last_seen_at is not None
        assert (status.software_version, status.last_fingerprint, status.current_fingerprint) == (
            "0.1.0",
            plan.fingerprint,
            plan.fingerprint,
        )


class TestFingerprintMoves:
    async def test_adding_a_point_moves_the_count(self, client):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        before = await fingerprint(client, paired.token)
        await upsert_points(
            client, site.site_id, device.device_id, [point_request(name="frequency", address=104)]
        )
        after = await fingerprint(client, paired.token)
        assert (before.split("@")[0], after.split("@")[0]) == ("2", "3")

    async def test_an_edit_by_raw_sql_moves_the_time(self, client, db):
        site, _, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        before = await fingerprint(client, paired.token)
        await into_the_next_second()
        await db.execute("UPDATE device_points SET scale_factor = 0.1 WHERE id = $1", points[0].id)
        after = await fingerprint(client, paired.token)
        assert after != before and after.split("@")[0] == before.split("@")[0]

    async def test_a_device_edit_by_raw_sql_moves_the_time(self, client, db):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        before = await fingerprint(client, paired.token)
        await into_the_next_second()
        await db.execute(
            "UPDATE devices SET host = '10.0.0.99' WHERE device_id = $1", device.device_id
        )
        assert await fingerprint(client, paired.token) != before

    async def test_disabling_polling_drops_the_points(self, client):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.put(
            f"/api/devices/site/{site.site_id}/devices/{device.device_id}",
            json=DeviceUpdate(poll_enabled=False).model_dump(mode="json", exclude_unset=True),
        )
        assert (await fingerprint(client, paired.token)).startswith("0@")

    async def test_pairing_settings_move_it(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        before = await fingerprint(client, paired.token)
        await into_the_next_second()
        changed = BOX.model_copy(update={"aggregator_host": "192.168.1.11"})
        response = await client.put(
            f"/api/edge-muxes/site/{site.site_id}", json=changed.model_dump(mode="json")
        )
        assert response.status_code == 200
        assert await fingerprint(client, paired.token) != before

    async def test_box_reports_dont_move_it(self, client):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        before = await fingerprint(client, paired.token)
        await client.post(
            "/api/edge/readings",
            headers=auth(paired.token),
            json=upload(device.device_id, [(points[0].id, 1.0)]),
        )
        assert await fingerprint(client, paired.token) == before


class TestReadingsUpload:
    async def test_stores_listed_points_and_reports_the_rest(self, client, db):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        response = await client.post(
            "/api/edge/readings",
            headers=auth(paired.token),
            json=upload(
                device.device_id, [(points[0].id, 12.5), (points[1].id, None), (99999, 1.0)]
            ),
        )
        assert response.status_code == 200, response.text
        result = EdgeReadingsResult.model_validate(response.json())
        assert (result.stored, result.rejected_point_ids, result.rejected_batches) == (
            2,
            [99999],
            0,
        )
        assert result.latest_timestamp == READ_AT
        assert result.fingerprint == await fingerprint(client, paired.token)

        rows = await db.fetch(
            "SELECT device_point_id, derived_value, timestamp, site_id FROM device_points_readings ORDER BY device_point_id"
        )
        assert [(row["device_point_id"], row["derived_value"]) for row in rows] == [
            (points[0].id, 12.5),
            (points[1].id, None),
        ]
        assert {(row["timestamp"], row["site_id"]) for row in rows} == {(READ_AT, site.site_id)}

    async def test_sending_it_again_changes_nothing(self, client, db):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        body = upload(device.device_id, [(points[0].id, 12.5)])
        for _ in range(2):
            assert (
                await client.post("/api/edge/readings", headers=auth(paired.token), json=body)
            ).status_code == 200
        assert await db.fetchval("SELECT count(*) FROM device_points_readings") == 1

    async def test_status_shows_what_the_box_reported(self, client):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.post(
            "/api/edge/readings",
            headers=auth(paired.token),
            json=upload(device.device_id, [(points[0].id, 1.0)]),
        )
        older = upload(device.device_id, [(points[0].id, 1.0)], at=READ_AT - timedelta(hours=1))
        await client.post("/api/edge/readings", headers=auth(paired.token), json=older)
        status = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert (status.queue_depth, status.last_fingerprint, status.last_reading_at) == (
            4,
            "box-plan",
            READ_AT,
        )

    async def test_readings_read_back_through_the_api(self, client):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.post(
            "/api/edge/readings",
            headers=auth(paired.token),
            json=upload(device.device_id, [(points[0].id, 7.0)]),
        )
        response = await client.get(
            f"/api/device-point-readings/site/{site.site_id}/device/{device.device_id}/latest"
        )
        assert response.status_code == 200, response.text
        assert "7.0" in response.text

    async def test_empty_upload_is_422(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        response = await client.post(
            "/api/edge/readings",
            headers=auth(paired.token),
            json={"fingerprint": "x", "batches": []},
        )
        assert response.status_code == 422


def status_report(*statuses: EdgeDeviceStatus, queue_depth: int = 2) -> dict[str, object]:
    return EdgeStatusReport(
        fingerprint="box-plan", queue_depth=queue_depth, devices=list(statuses)
    ).model_dump(mode="json")


def device_status(device_id: int, state: str, error: str | None = None) -> EdgeDeviceStatus:
    return EdgeDeviceStatus.model_validate(
        {
            "device_id": device_id,
            "state": state,
            "checked_at": READ_AT,
            "last_ok_at": None,
            "error": error,
        }
    )


class TestStatusReport:
    async def test_the_mux_shows_each_device_as_reported(self, client):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        response = await client.post(
            "/api/edge/status",
            headers=auth(paired.token),
            json=status_report(
                device_status(device.device_id, "failing", "cannot connect to 10.0.0.5:502")
            ),
        )
        assert response.status_code == 200, response.text
        result = EdgeStatusResult.model_validate(response.json())
        assert result.rejected_device_ids == []
        assert result.fingerprint == await fingerprint(client, paired.token)

        mux = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert [
            (health.device_id, health.device_name, health.state, health.error)
            for health in mux.devices
        ] == [
            (device.device_id, device.name, "failing", "cannot connect to 10.0.0.5:502"),
        ]
        assert (mux.queue_depth, mux.software_version, mux.last_fingerprint) == (
            2,
            "0.1.0",
            "box-plan",
        )
        assert mux.last_seen_at is not None

    async def test_each_report_replaces_the_last(self, client):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        for state in ("failing", "ok"):
            await client.post(
                "/api/edge/status",
                headers=auth(paired.token),
                json=status_report(device_status(device.device_id, state)),
            )
        mux = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert [health.state for health in mux.devices] == ["ok"]

    async def test_a_device_not_in_the_plan_is_dropped(self, client):
        site, device, _ = await edge_site(client)
        other_site = await create_site(client, name="Another Site")
        other_device = await create_device(client, other_site.site_id)
        paired = await pair(client, site.site_id)
        response = await client.post(
            "/api/edge/status",
            headers=auth(paired.token),
            json=status_report(
                device_status(device.device_id, "ok"), device_status(other_device.device_id, "ok")
            ),
        )
        assert EdgeStatusResult.model_validate(response.json()).rejected_device_ids == [
            other_device.device_id
        ]
        assert await db_status_devices(client, site.site_id) == [device.device_id]

    async def test_unpairing_forgets_the_status(self, client, db):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.post(
            "/api/edge/status",
            headers=auth(paired.token),
            json=status_report(device_status(device.device_id, "ok")),
        )
        unpaired = EdgeMuxResponse.model_validate(
            (await client.delete(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert [health.device_id for health in unpaired.devices] == [device.device_id]
        assert await db.fetchval("SELECT count(*) FROM edge_device_status") == 0

    async def test_the_box_needs_its_token(self, client):
        site, device, _ = await edge_site(client)
        await pair(client, site.site_id)
        response = await client.post(
            "/api/edge/status", json=status_report(device_status(device.device_id, "ok"))
        )
        assert response.status_code == 401

    async def test_unknown_state_is_422(self, client):
        site, device, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        body = status_report(device_status(device.device_id, "ok"))
        devices = body["devices"]
        assert isinstance(devices, list)
        response = await client.post(
            "/api/edge/status",
            headers=auth(paired.token),
            json=body | {"devices": [devices[0] | {"state": "flaky"}]},
        )
        assert response.status_code == 422


async def db_status_devices(client: AsyncClient, site_id: int) -> list[int]:
    mux = EdgeMuxResponse.model_validate(
        (await client.get(f"/api/edge-muxes/site/{site_id}")).json()
    )
    return [health.device_id for health in mux.devices]


class TestPointsOnTheBox:
    async def test_users_see_the_plan_the_box_reads(self, client):
        site, device, points = await edge_site(client)
        paired = await pair(client, site.site_id)
        response = await client.get(f"/api/edge-muxes/site/{site.site_id}/poll-plan")
        assert response.status_code == 200, response.text
        plan = EdgePollPlan.model_validate(response.json())
        assert plan.fingerprint == await fingerprint(client, paired.token)
        assert [planned.device_id for planned in plan.devices] == [device.device_id]
        assert sorted(point.device_point_id for point in plan.devices[0].points) == sorted(
            point.id for point in points
        )

    async def test_unpaired_site_is_404(self, client):
        site, _, _ = await edge_site(client)
        response = await client.get(f"/api/edge-muxes/site/{site.site_id}/poll-plan")
        assert response.status_code == 404


class TestTokenUse:
    async def test_a_box_call_records_when_and_from_where(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        assert (paired.mux.last_used_at, paired.mux.last_used_ip) == (None, None)
        headers = auth(paired.token) | {"X-Real-IP": "198.51.100.20"}
        assert (await client.get("/api/edge/poll-plan", headers=headers)).status_code == 200
        mux = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert mux.last_used_at is not None
        assert mux.last_used_ip == "198.51.100.20"

    async def test_written_at_most_once_a_minute(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        await client.get(
            "/api/edge/poll-plan", headers=auth(paired.token) | {"X-Real-IP": "198.51.100.20"}
        )
        first = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        await client.get(
            "/api/edge/poll-plan", headers=auth(paired.token) | {"X-Real-IP": "198.51.100.21"}
        )
        second = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert (second.last_used_at, second.last_used_ip) == (first.last_used_at, "198.51.100.20")

    async def test_an_older_use_is_overwritten(self, client, db):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        await db.execute(
            "UPDATE edge_muxes SET last_used_at = now() - interval '2 minutes', last_used_ip = '198.51.100.1'"
            " WHERE site_id = $1",
            site.site_id,
        )
        await client.get(
            "/api/edge/poll-plan", headers=auth(paired.token) | {"X-Real-IP": "198.51.100.2"}
        )
        mux = EdgeMuxResponse.model_validate(
            (await client.get(f"/api/edge-muxes/site/{site.site_id}")).json()
        )
        assert mux.last_used_ip == "198.51.100.2"

    async def test_using_the_token_does_not_move_the_fingerprint(self, client):
        site, _, _ = await edge_site(client)
        paired = await pair(client, site.site_id)
        before = await fingerprint(client, paired.token)
        await into_the_next_second()
        assert await fingerprint(client, paired.token) == before


class TestPairingHosts:
    async def test_a_loopback_or_metadata_aggregator_is_422(self, client):
        site, _, _ = await edge_site(client)
        for host in ("127.0.0.1", "169.254.169.254", "localhost", "metadata.google.internal"):
            bad = BOX.model_dump(mode="json") | {"aggregator_host": host}
            assert (
                await client.post(f"/api/edge-muxes/site/{site.site_id}", json=bad)
            ).status_code == 422, host
        await pair(client, site.site_id)
        bad = BOX.model_dump(mode="json") | {"aggregator_host": "169.254.169.254"}
        assert (
            await client.put(f"/api/edge-muxes/site/{site.site_id}", json=bad)
        ).status_code == 422

    async def test_pairing_needs_configure_site(self, client, client_for):
        site, _, _ = await edge_site(client)
        async with client_for("engineer", site_ids=[site.site_id]) as engineer:
            response = await engineer.post(
                f"/api/edge-muxes/site/{site.site_id}", json=BOX.model_dump(mode="json")
            )
            assert response.status_code == 403
        async with client_for("site_admin", site_ids=[site.site_id]) as admin:
            response = await admin.post(
                f"/api/edge-muxes/site/{site.site_id}", json=BOX.model_dump(mode="json")
            )
            assert response.status_code == 201

    async def test_the_list_holds_only_accessible_sites(self, client, client_for):
        first, _, _ = await edge_site(client)
        second = await create_site(client, name="Second Edge Site", acquisition_mode="edge")
        await pair(client, first.site_id)
        await pair(client, second.site_id)
        async with client_for("site_admin", site_ids=[second.site_id]) as admin:
            response = await admin.get("/api/edge-muxes")
        assert response.status_code == 200
        assert [
            mux.site_id
            for mux in TypeAdapter(list[EdgeMuxResponse]).validate_python(response.json())
        ] == [second.site_id]
