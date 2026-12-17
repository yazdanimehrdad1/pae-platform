"""Integration tests for the audit log: recording (api/middleware/audit.py) and GET /api/audit-events.

Guards: every authenticated change request is stored once with who, the route template, path
params, site, status and client address (refusals and errors included; reads, 401s and the edge
box's calls are not); super_admin reads every event, an admin only its sites' (403 for another
site), engineers and the service account none; newest first, paged by `before`, limit capped.
The response is the standard audit shape shared with intelli-gateway (AuditEvent): source
backend-ot, actor/actor_roles, action from the method, target/target_params, outcome and detail
from the status.
"""

from constants.audit import AUDIT_EVENTS_MAX_LIMIT
from integration.factories import create_device, create_site
from schemas.api_models import DeviceUpdate
from schemas.api_models.audit_events import AuditEventsPage

URL = "/api/audit-events"


async def audit_page(client, **params: object) -> AuditEventsPage:
    response = await client.get(URL, params=params)
    assert response.status_code == 200, response.text
    return AuditEventsPage.model_validate(response.json())


class TestRecording:
    async def test_a_change_is_recorded_with_its_route_template(self, client):
        site = await create_site(client)
        device = await create_device(client, site.site_id)
        response = await client.put(
            f"/api/devices/site/{site.site_id}/devices/{device.device_id}",
            json=DeviceUpdate(name="renamed").model_dump(mode="json", exclude_unset=True),
            headers={"X-Real-IP": "203.0.113.5"},
        )
        assert response.status_code == 200, response.text

        newest = (await audit_page(client, limit=1)).events[0]
        assert newest.source == "backend-ot"
        assert (newest.actor, newest.actor_roles, newest.action) == (
            "user-1",
            ["super_admin"],
            "update",
        )
        assert newest.target == "/api/devices/site/{site_id}/devices/{device_id}"
        assert newest.target_params == {
            "site_id": str(site.site_id),
            "device_id": str(device.device_id),
        }
        assert (newest.site_id, newest.outcome, newest.detail) == (site.site_id, "ok", "HTTP 200")
        assert newest.client_ip == "203.0.113.5"
        assert newest.occurred_at.tzinfo is not None

    async def test_the_response_has_the_standard_shape(self, client):
        await create_site(client)
        response = await client.get(URL, params={"limit": 1})
        assert response.status_code == 200, response.text
        assert list(response.json()) == ["events", "next_before"]
        assert list(response.json()["events"][0]) == [
            "id",
            "occurred_at",
            "source",
            "actor",
            "actor_roles",
            "action",
            "target",
            "target_params",
            "site_id",
            "outcome",
            "detail",
            "client_ip",
        ]

    async def test_errors_and_refusals_are_recorded_reads_are_not(self, client, client_for, db):
        site = await create_site(client)
        await client.get(f"/api/sites/{site.site_id}")
        assert (
            await client.delete(f"/api/devices/site/{site.site_id}/devices/999999")
        ).status_code == 404
        async with client_for("engineer", site_ids=[site.site_id]) as engineer:
            assert (
                await engineer.delete(f"/api/devices/site/{site.site_id}/devices/999999")
            ).status_code == 403
        async with client_for(None) as anonymous:
            assert (
                await anonymous.delete(f"/api/devices/site/{site.site_id}/devices/999999")
            ).status_code == 401

        rows = await db.fetch("SELECT method, status_code, roles FROM audit_events ORDER BY id")
        assert [(row["method"], row["status_code"], list(row["roles"])) for row in rows] == [
            ("POST", 201, ["super_admin"]),  # create_site
            ("DELETE", 404, ["super_admin"]),
            ("DELETE", 403, ["engineer"]),
        ]
        page = await audit_page(client)
        assert [(event.action, event.outcome, event.detail) for event in page.events] == [
            ("delete", "refused", "HTTP 403"),
            ("delete", "refused", "HTTP 404"),
            ("create", "ok", "HTTP 201"),
        ]


class TestReading:
    async def test_super_admin_sees_all_newest_first_and_pages(self, client):
        for name in ("A", "B", "C"):
            await create_site(client, name=name)
        first = await audit_page(client, limit=2)
        assert [event.target for event in first.events] == ["/api/sites", "/api/sites"]
        assert first.next_before == first.events[-1].id
        second = await audit_page(client, limit=2, before=first.next_before)
        assert len(second.events) == 1 and second.next_before is None
        assert second.events[0].id < first.events[-1].id

    async def test_site_filter(self, client):
        first = await create_site(client, name="A")
        second = await create_site(client, name="B")
        await client.delete(f"/api/cloud-links/site/{first.site_id}")
        await client.delete(f"/api/cloud-links/site/{second.site_id}")
        page = await audit_page(client, site_id=second.site_id)
        assert [event.site_id for event in page.events] == [second.site_id]

    async def test_an_admin_sees_only_its_sites(self, client, client_for):
        mine = await create_site(client, name="Mine")
        other = await create_site(client, name="Other")
        await client.delete(f"/api/cloud-links/site/{mine.site_id}")
        await client.delete(f"/api/cloud-links/site/{other.site_id}")
        async with client_for("site_admin", site_ids=[mine.site_id]) as admin:
            page = await audit_page(admin)
            assert {event.site_id for event in page.events} == {mine.site_id}
            assert (await admin.get(URL, params={"site_id": other.site_id})).status_code == 403

    async def test_engineers_and_the_service_account_are_403(self, client_for):
        for role in ("engineer", "service"):
            async with client_for(role) as caller:
                assert (await caller.get(URL)).status_code == 403, role

    async def test_limit_is_capped(self, client):
        assert (
            await client.get(URL, params={"limit": AUDIT_EVENTS_MAX_LIMIT + 1})
        ).status_code == 422
        assert (await client.get(URL, params={"limit": 0})).status_code == 422
        page = await audit_page(client, limit=AUDIT_EVENTS_MAX_LIMIT)
        assert page.events == []
