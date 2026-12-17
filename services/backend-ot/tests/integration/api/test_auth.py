"""Authentication and authorization against the real app and database (api/auth.py).

Invariants guarded:
- /api/healthz, /api/readyz and the edge box's /api/edge/* need no user token; everything else is
  401 without one.
- The role matrix: for one representative route of every router, each role (super_admin, admin,
  engineer, service) is let through exactly when its permissions hold the route's permission
  (read for GET, the router's own for changes) AND the site is one it can access (engineers and
  admins: granted sites; super_admin and service: all). Refused = 403, never a pass.
- Cross-site lists (sites, site profiles) hold only the caller's sites.
"""

from dataclasses import dataclass

import pytest
from pydantic import TypeAdapter

from constants.auth import (
    AUTH_ALL_SITES_ROLES,
    AUTH_PERMISSION_CONFIGURE_SITE,
    AUTH_PERMISSION_EDIT_ALARMS,
    AUTH_PERMISSION_EDIT_DASHBOARDS,
    AUTH_PERMISSION_EDIT_REPORTS,
    AUTH_PERMISSION_EXPORT,
    AUTH_PERMISSION_LIVE_STREAM,
    AUTH_PERMISSION_MANAGE_SITES,
    AUTH_PERMISSION_READ,
    AUTH_PERMISSION_VIEW_AUDIT,
    AUTH_ROLE_ENGINEER,
    AUTH_ROLE_PERMISSIONS,
    AUTH_ROLE_SERVICE,
    AUTH_ROLE_SITE_ADMIN,
    AUTH_ROLE_SUPER_ADMIN,
)
from integration.factories import create_device, create_site, site_request
from schemas.api_models import SiteResponse, SiteUpdateRequest
from schemas.site_profiles import SiteProfileInfo

ROLES = (AUTH_ROLE_SUPER_ADMIN, AUTH_ROLE_SITE_ADMIN, AUTH_ROLE_ENGINEER, AUTH_ROLE_SERVICE)
MISSING_ID = 999_999


@dataclass(frozen=True)
class Case:
    """One route: its method, its path ({site}/{device} filled in), the permission it needs, and
    whether it names a site (then site access applies too)."""

    method: str
    path: str
    permission: str
    names_site: bool = True
    json: dict[str, object] | None = None


CASES = [
    # sites
    Case("GET", "/api/sites/{site}", AUTH_PERMISSION_READ),
    Case(
        "PUT",
        "/api/sites/{site}",
        AUTH_PERMISSION_CONFIGURE_SITE,
        json=SiteUpdateRequest(operator="Changed").model_dump(mode="json", exclude_unset=True),
    ),
    Case("POST", "/api/sites/{site}/restore", AUTH_PERMISSION_MANAGE_SITES),
    Case("PUT", "/api/sites/{site}/sld", AUTH_PERMISSION_CONFIGURE_SITE, json={}),
    # devices (and PV arrays)
    Case("GET", "/api/devices/site/{site}/devices", AUTH_PERMISSION_READ),
    Case(
        "DELETE", f"/api/devices/site/{{site}}/devices/{MISSING_ID}", AUTH_PERMISSION_CONFIGURE_SITE
    ),
    Case(
        "PUT",
        "/api/devices/site/{site}/devices/{device}/pv-array",
        AUTH_PERMISSION_CONFIGURE_SITE,
        json={},
    ),
    # device points and their CSV
    Case("GET", "/api/device-points/site/{site}/device/{device}", AUTH_PERMISSION_READ),
    Case(
        "DELETE",
        "/api/device-points/site/{site}/device/{device}/scan-ranges",
        AUTH_PERMISSION_CONFIGURE_SITE,
    ),
    Case("GET", "/api/device-points/site/{site}/device/{device}/csv", AUTH_PERMISSION_READ),
    Case(
        "POST",
        "/api/device-points/site/{site}/device/{device}/csv-import",
        AUTH_PERMISSION_CONFIGURE_SITE,
    ),
    Case("GET", "/api/device-points/csv-template", AUTH_PERMISSION_READ, names_site=False),
    # readings, exports
    Case(
        "GET", "/api/device-point-readings/site/{site}/device/{device}/latest", AUTH_PERMISSION_READ
    ),
    Case("POST", "/api/historian-exports/site/{site}", AUTH_PERMISSION_EXPORT, json={}),
    Case(
        "GET",
        "/api/csv-exports/raw-register-map-csv?type=modbus",
        AUTH_PERMISSION_READ,
        names_site=False,
    ),
    # alarms, reports, dashboards, site functions
    Case("GET", "/api/alarms/site/{site}/definitions", AUTH_PERMISSION_READ),
    Case(
        "DELETE", f"/api/alarms/site/{{site}}/definitions/{MISSING_ID}", AUTH_PERMISSION_EDIT_ALARMS
    ),
    Case("GET", "/api/reports/site/{site}/templates", AUTH_PERMISSION_READ),
    Case(
        "DELETE", f"/api/reports/site/{{site}}/templates/{MISSING_ID}", AUTH_PERMISSION_EDIT_REPORTS
    ),
    Case("POST", "/api/reports/site/{site}/runs", AUTH_PERMISSION_EDIT_REPORTS, json={}),
    Case("GET", "/api/site-dashboards/site/{site}", AUTH_PERMISSION_READ),
    Case(
        "DELETE",
        f"/api/site-dashboards/site/{{site}}/{MISSING_ID}",
        AUTH_PERMISSION_EDIT_DASHBOARDS,
    ),
    Case("GET", "/api/site-functions/site/{site}", AUTH_PERMISSION_READ),
    # acquisition: cloud links, edge muxes, probes
    Case("GET", "/api/cloud-links/site/{site}", AUTH_PERMISSION_READ),
    Case("DELETE", "/api/cloud-links/site/{site}", AUTH_PERMISSION_CONFIGURE_SITE),
    Case("GET", "/api/edge-muxes/site/{site}", AUTH_PERMISSION_READ),
    Case("DELETE", "/api/edge-muxes/site/{site}", AUTH_PERMISSION_CONFIGURE_SITE),
    Case("GET", f"/api/healthz/site/{{site}}/device/{MISSING_ID}", AUTH_PERMISSION_READ),
    # live streams (no site in the path: their own tests cover the site of a session)
    Case(
        "GET",
        "/api/modbus-live-stream-raw-registers/sessions",
        AUTH_PERMISSION_READ,
        names_site=False,
    ),
    Case(
        "DELETE",
        "/api/modbus-live-stream-raw-registers/stream/no-such-session",
        AUTH_PERMISSION_LIVE_STREAM,
        names_site=False,
    ),
    Case(
        "GET",
        "/api/modbus-live-stream-register-snapshot/registers?session_id=x",
        AUTH_PERMISSION_LIVE_STREAM,
        names_site=False,
    ),
    # audit log
    Case("GET", "/api/audit-events?site_id={site}", AUTH_PERMISSION_VIEW_AUDIT),
]


def expected_allowed(role: str, case: Case, granted: bool) -> bool:
    if case.permission not in AUTH_ROLE_PERMISSIONS[role]:
        return False
    return granted or not case.names_site or role in AUTH_ALL_SITES_ROLES


class TestRoleMatrix:
    @pytest.mark.parametrize("case", CASES, ids=[f"{case.method} {case.path}" for case in CASES])
    async def test_each_role_on_a_granted_and_another_site(self, client, client_for, case):
        granted_site = await create_site(client, name="Granted")
        other_site = await create_site(client, name="Other")
        devices = {
            site.site_id: (await create_device(client, site.site_id)).device_id
            for site in (granted_site, other_site)
        }
        for role in ROLES:
            async with client_for(role, site_ids=[granted_site.site_id]) as caller:
                for site, granted in ((granted_site, True), (other_site, False)):
                    path = case.path.format(site=site.site_id, device=devices[site.site_id])
                    response = await caller.request(case.method, path, json=case.json)
                    outcome = (role, granted, response.status_code, response.text[:200])
                    if expected_allowed(role, case, granted):
                        assert response.status_code not in (401, 403), outcome
                    else:
                        assert response.status_code == 403, outcome

    async def test_creating_a_site_needs_manage_sites(self, client_for):
        body = site_request(name="New").model_dump(mode="json")
        for role in (AUTH_ROLE_SITE_ADMIN, AUTH_ROLE_ENGINEER, AUTH_ROLE_SERVICE):
            async with client_for(role) as caller:
                assert (await caller.post("/api/sites", json=body)).status_code == 403, role


class TestOpenRoutes:
    async def test_healthz_readyz_and_edge_need_no_user_token(self, client_for):
        async with client_for(None) as anonymous:
            assert (await anonymous.get("/api/healthz")).status_code == 200
            assert (await anonymous.get("/api/readyz")).status_code in (200, 503)
            # The box's own token check answers, not the user login.
            response = await anonymous.get("/api/edge/poll-plan")
            assert response.status_code == 401
            assert "edge mux token" in response.text

    async def test_everything_else_is_401_without_a_token(self, client_for):
        async with client_for(None) as anonymous:
            for path in (
                "/api/sites",
                "/api/health_modbus_client",
                "/api/healthz/site/1001",
                "/api/audit-events",
            ):
                response = await anonymous.get(path)
                assert response.status_code == 401, path
                assert response.headers["www-authenticate"] == "Bearer"


class TestCrossSiteLists:
    async def test_sites_list_holds_only_accessible_sites(self, client, client_for):
        granted = await create_site(client, name="Granted")
        await create_site(client, name="Other")
        async with client_for(AUTH_ROLE_ENGINEER, site_ids=[granted.site_id]) as engineer:
            response = await engineer.get("/api/sites")
        assert response.status_code == 200
        sites = TypeAdapter(list[SiteResponse]).validate_python(response.json())
        assert [site.site_id for site in sites] == [granted.site_id]
        async with client_for(AUTH_ROLE_SERVICE) as service:
            assert len((await service.get("/api/sites")).json()) == 2

    async def test_site_profiles_held_by_another_site_are_left_out(self, client, client_for):
        profiles = TypeAdapter(list[SiteProfileInfo]).validate_python(
            (await client.get("/api/site-profiles")).json()
        )
        key = profiles[0].key
        holder = await create_site(client, name="Holder", profile=key)
        mine = await create_site(client, name="Mine")
        async with client_for(AUTH_ROLE_SITE_ADMIN, site_ids=[mine.site_id]) as admin:
            seen = TypeAdapter(list[SiteProfileInfo]).validate_python(
                (await admin.get("/api/site-profiles")).json()
            )
        assert key not in {profile.key for profile in seen}
        async with client_for(AUTH_ROLE_SITE_ADMIN, site_ids=[holder.site_id]) as admin:
            seen = TypeAdapter(list[SiteProfileInfo]).validate_python(
                (await admin.get("/api/site-profiles")).json()
            )
        assert key in {profile.key for profile in seen}
