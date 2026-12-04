"""
Integration tests for /api/site-dashboards.

Guards site dashboards against a real database: create/list/get/update/delete per site, new ones
added last and reordered on request, names unique per site ignoring case, a definition checked
against its site on save (400 with every problem), saves on an outdated version refused (409 with
the current version) and every save bumping it, a point deleted after saving reported as a
problem on read, the panel-type catalog served without a site, and unknown sites and dashboards 404 (including another site's dashboard). A site
ranks up to 5 dashboards (1 first, each rank once) for the Sites page; its first one gets rank 1.
"""

from httpx import AsyncClient
from pydantic import TypeAdapter

from integration.factories import create_device, create_site, point_request, upsert_points
from schemas.api_models import DevicePointResponse
from schemas.dashboards import (
    DashboardDefinition,
    DashboardTime,
    GridPosition,
    LatestTablePanel,
    PointTarget,
    TextPanel,
    TimeseriesPanel,
)
from schemas.dashboards.api import (
    PanelTypeSpec,
    SiteDashboardCreateRequest,
    SiteDashboardOrderRequest,
    SiteDashboardRankingRequest,
    SiteDashboardResponse,
    SiteDashboardUpdateRequest,
)
from schemas.tests_models import (
    ApiErrorDetail,
    ApiErrorResponse,
    ApiValidationErrorResponse,
    ApiVersionConflictResponse,
)

DASHBOARD_LIST = TypeAdapter(list[SiteDashboardResponse])
PANEL_TYPE_LIST = TypeAdapter(list[PanelTypeSpec])
GRID = GridPosition(x=0, y=0, w=12, h=8)


def dashboards_url(site_id: int, path: str = "") -> str:
    return f"/api/site-dashboards/site/{site_id}{path}"


def power_chart(point_id: int, panel_id: str = "power") -> TimeseriesPanel:
    return TimeseriesPanel(
        type="timeseries",
        id=panel_id,
        grid=GRID,
        targets=[PointTarget(kind="point", point_id=point_id)],
    )


async def site_with_power(client: AsyncClient) -> tuple[int, int, DevicePointResponse]:
    site = await create_site(client)
    device = await create_device(client, site.site_id, name="meter_1")
    [power] = await upsert_points(
        client, site.site_id, device.device_id, [point_request(name="active_power", unit="kW")]
    )
    return site.site_id, device.device_id, power


async def create_dashboard(
    client: AsyncClient, site_id: int, name: str, *panels
) -> SiteDashboardResponse:
    request = SiteDashboardCreateRequest(
        name=name, definition=DashboardDefinition(panels=list(panels))
    )
    response = await client.post(dashboards_url(site_id), json=request.model_dump(mode="json"))
    assert response.status_code == 201, response.text
    return SiteDashboardResponse.model_validate(response.json())


async def list_dashboards(client: AsyncClient, site_id: int) -> list[SiteDashboardResponse]:
    response = await client.get(dashboards_url(site_id))
    assert response.status_code == 200, response.text
    return DASHBOARD_LIST.validate_python(response.json())


def error_of(response, status_code: int) -> ApiErrorDetail:
    assert response.status_code == status_code, response.text
    error = ApiErrorResponse.model_validate(response.json())
    assert isinstance(error.detail, ApiErrorDetail)
    return error.detail


class TestCreateAndRead:
    async def test_create_then_list_and_get(self, client):
        site_id, _, power = await site_with_power(client)
        created = await create_dashboard(client, site_id, "Overview", power_chart(power.id))

        assert (created.site_id, created.name, created.version, created.position) == (
            site_id,
            "Overview",
            1,
            0,
        )
        assert created.problems == []
        assert created.definition.panels == [power_chart(power.id)]

        fetched = await client.get(dashboards_url(site_id, f"/{created.id}"))
        assert fetched.status_code == 200
        assert SiteDashboardResponse.model_validate(fetched.json()) == created
        assert await list_dashboards(client, site_id) == [created]

    async def test_new_dashboard_defaults_to_an_empty_definition(self, client):
        site = await create_site(client)
        response = await client.post(
            dashboards_url(site.site_id),
            json=SiteDashboardCreateRequest(name="Blank").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert response.status_code == 201, response.text
        assert (
            SiteDashboardResponse.model_validate(response.json()).definition
            == DashboardDefinition()
        )

    async def test_new_dashboards_go_last(self, client):
        site = await create_site(client)
        first = await create_dashboard(client, site.site_id, "First")
        second = await create_dashboard(client, site.site_id, "Second")
        assert (first.position, second.position) == (0, 1)
        assert [dashboard.name for dashboard in await list_dashboards(client, site.site_id)] == [
            "First",
            "Second",
        ]

    async def test_dashboards_are_per_site(self, client):
        site_id, _, power = await site_with_power(client)
        other = await create_site(client, name="Other Site")
        dashboard = await create_dashboard(client, site_id, "Overview", power_chart(power.id))
        assert await list_dashboards(client, other.site_id) == []
        response = await client.get(dashboards_url(other.site_id, f"/{dashboard.id}"))
        assert error_of(response, 404).error == "NotFoundError"


class TestCreateRefused:
    async def test_definition_must_fit_the_site(self, client):
        site_id, _, power = await site_with_power(client)
        request = SiteDashboardCreateRequest(
            name="Bad",
            definition=DashboardDefinition(
                panels=[
                    power_chart(power.id),
                    LatestTablePanel(
                        type="latest_table",
                        id="table",
                        grid=GRID,
                        targets=[PointTarget(kind="point", point_id=999_999)],
                    ),
                ]
            ),
        )
        response = await client.post(dashboards_url(site_id), json=request.model_dump(mode="json"))
        assert response.status_code == 400
        assert ApiValidationErrorResponse.model_validate(response.json()).detail.errors == [
            "table: point 999999 is not on this site"
        ]
        assert await list_dashboards(client, site_id) == []

    async def test_name_unique_per_site_ignoring_case(self, client):
        site = await create_site(client)
        await create_dashboard(client, site.site_id, "Overview")
        response = await client.post(
            dashboards_url(site.site_id),
            json=SiteDashboardCreateRequest(name="OVERVIEW").model_dump(mode="json"),
        )
        assert error_of(response, 409).error == "ConflictError"

    async def test_unknown_site_is_404(self, client):
        response = await client.post(
            dashboards_url(4242), json=SiteDashboardCreateRequest(name="X").model_dump(mode="json")
        )
        assert error_of(response, 404).error == "NotFoundError"

    async def test_malformed_definition_is_422(self, client):
        site = await create_site(client)
        valid = SiteDashboardCreateRequest(name="X").model_dump(mode="json")
        response = await client.post(
            dashboards_url(site.site_id), json=valid | {"definition": {"panels": [{"type": "pie"}]}}
        )
        assert response.status_code == 422


class TestUpdate:
    async def test_update_bumps_the_version_and_keeps_omitted_fields(self, client):
        site_id, _, power = await site_with_power(client)
        dashboard = await create_dashboard(client, site_id, "Overview", power_chart(power.id))
        definition = DashboardDefinition(
            time=DashboardTime(range="1W", refresh_seconds=0),
            panels=[
                power_chart(power.id),
                TextPanel(type="text", id="notes", grid=GRID, body="Check the meter"),
            ],
        )
        response = await client.put(
            dashboards_url(site_id, f"/{dashboard.id}"),
            json=SiteDashboardUpdateRequest(version=1, definition=definition).model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert response.status_code == 200, response.text
        updated = SiteDashboardResponse.model_validate(response.json())
        assert (updated.name, updated.version, updated.definition) == ("Overview", 2, definition)

        renamed = await client.put(
            dashboards_url(site_id, f"/{dashboard.id}"),
            json=SiteDashboardUpdateRequest(version=2, name="Main").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        renamed_dashboard = SiteDashboardResponse.model_validate(renamed.json())
        assert (
            renamed_dashboard.name,
            renamed_dashboard.version,
            renamed_dashboard.definition,
        ) == ("Main", 3, definition)

    async def test_save_on_an_outdated_version_is_409(self, client):
        site = await create_site(client)
        dashboard = await create_dashboard(client, site.site_id, "Overview")
        url = dashboards_url(site.site_id, f"/{dashboard.id}")
        first = await client.put(
            url,
            json=SiteDashboardUpdateRequest(version=1, name="Mine").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert first.status_code == 200

        second = await client.put(
            url,
            json=SiteDashboardUpdateRequest(version=1, name="Theirs").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert second.status_code == 409
        conflict = ApiVersionConflictResponse.model_validate(second.json())
        assert conflict.detail.current_version == 2
        assert SiteDashboardResponse.model_validate((await client.get(url)).json()).name == "Mine"

    async def test_definition_checked_like_on_create(self, client):
        site = await create_site(client)
        dashboard = await create_dashboard(client, site.site_id, "Overview")
        request = SiteDashboardUpdateRequest(
            version=1, definition=DashboardDefinition(panels=[power_chart(999_999)])
        )
        response = await client.put(
            dashboards_url(site.site_id, f"/{dashboard.id}"),
            json=request.model_dump(mode="json", exclude_unset=True),
        )
        assert response.status_code == 400
        assert ApiValidationErrorResponse.model_validate(response.json()).detail.errors == [
            "power: point 999999 is not on this site"
        ]

    async def test_rename_onto_another_dashboard_is_409(self, client):
        site = await create_site(client)
        await create_dashboard(client, site.site_id, "Overview")
        other = await create_dashboard(client, site.site_id, "Batteries")
        response = await client.put(
            dashboards_url(site.site_id, f"/{other.id}"),
            json=SiteDashboardUpdateRequest(version=1, name="overview").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert error_of(response, 409).error == "ConflictError"

    async def test_unknown_dashboard_is_404(self, client):
        site = await create_site(client)
        response = await client.put(
            dashboards_url(site.site_id, "/4242"),
            json=SiteDashboardUpdateRequest(version=1, name="X").model_dump(
                mode="json", exclude_unset=True
            ),
        )
        assert error_of(response, 404).error == "NotFoundError"


class TestProblemsOnRead:
    async def test_a_point_deleted_after_saving_is_a_problem(self, client):
        site_id, device_id, power = await site_with_power(client)
        dashboard = await create_dashboard(client, site_id, "Overview", power_chart(power.id))
        deleted = await client.delete(
            f"/api/device-points/site/{site_id}/device/{device_id}",
            params={"point_ids": [power.id]},
        )
        assert deleted.status_code == 200

        [listed] = await list_dashboards(client, site_id)
        assert listed.id == dashboard.id
        assert listed.problems == ['power: point "active_power" on "meter_1" was deleted']
        assert listed.definition == dashboard.definition

    async def test_a_deleted_device_is_named(self, client):
        site_id, device_id, power = await site_with_power(client)
        await create_dashboard(client, site_id, "Overview", power_chart(power.id))
        deleted = await client.delete(f"/api/devices/site/{site_id}/devices/{device_id}")
        assert deleted.status_code == 200, deleted.text

        [listed] = await list_dashboards(client, site_id)
        assert listed.problems == ['power: point "active_power": its device "meter_1" was deleted']

    async def test_a_restored_point_fits_again(self, client):
        site_id, device_id, power = await site_with_power(client)
        await create_dashboard(client, site_id, "Overview", power_chart(power.id))
        points_url = f"/api/device-points/site/{site_id}/device/{device_id}"
        assert (
            await client.delete(points_url, params={"point_ids": [power.id]})
        ).status_code == 200
        restored = await client.post(f"{points_url}/{power.id}/restore")
        assert restored.status_code == 200, restored.text

        [listed] = await list_dashboards(client, site_id)
        assert listed.problems == []


class TestOrderAndDelete:
    async def test_reorder(self, client):
        site = await create_site(client)
        first = await create_dashboard(client, site.site_id, "First")
        second = await create_dashboard(client, site.site_id, "Second")
        response = await client.put(
            dashboards_url(site.site_id, "/order"),
            json=SiteDashboardOrderRequest(dashboard_ids=[second.id, first.id]).model_dump(
                mode="json"
            ),
        )
        assert response.status_code == 200, response.text
        assert [
            (dashboard.id, dashboard.position)
            for dashboard in DASHBOARD_LIST.validate_python(response.json())
        ] == [(second.id, 0), (first.id, 1)]
        assert [dashboard.id for dashboard in await list_dashboards(client, site.site_id)] == [
            second.id,
            first.id,
        ]

    async def test_reorder_must_name_every_dashboard_once(self, client):
        site = await create_site(client)
        first = await create_dashboard(client, site.site_id, "First")
        await create_dashboard(client, site.site_id, "Second")
        for dashboard_ids in ([first.id], [first.id, first.id], [first.id, 4242]):
            response = await client.put(
                dashboards_url(site.site_id, "/order"),
                json=SiteDashboardOrderRequest(dashboard_ids=dashboard_ids).model_dump(mode="json"),
            )
            assert error_of(response, 400).error == "ValidationError"

    async def test_delete_returns_it_and_removes_it(self, client):
        site = await create_site(client)
        dashboard = await create_dashboard(client, site.site_id, "Overview")
        response = await client.delete(dashboards_url(site.site_id, f"/{dashboard.id}"))
        assert response.status_code == 200
        assert SiteDashboardResponse.model_validate(response.json()).id == dashboard.id
        assert await list_dashboards(client, site.site_id) == []
        again = await client.delete(dashboards_url(site.site_id, f"/{dashboard.id}"))
        assert error_of(again, 404).error == "NotFoundError"

    async def test_deleting_the_site_deletes_its_dashboards(self, client, db):
        site = await create_site(client)
        await create_dashboard(client, site.site_id, "Overview")
        await db.execute("DELETE FROM sites WHERE id = $1", site.site_id)
        assert await db.fetchval("SELECT count(*) FROM site_dashboards") == 0


def ranks(dashboards: list[SiteDashboardResponse]) -> dict[str, int | None]:
    return {dashboard.name: dashboard.rank for dashboard in dashboards}


async def rank(client: AsyncClient, site_id: int, dashboard_ids: list[int]):
    return await client.put(
        dashboards_url(site_id, "/ranking"),
        json=SiteDashboardRankingRequest(dashboard_ids=dashboard_ids).model_dump(mode="json"),
    )


class TestRanking:
    async def test_the_first_dashboard_gets_rank_1(self, client):
        site = await create_site(client)
        first = await create_dashboard(client, site.site_id, "First")
        second = await create_dashboard(client, site.site_id, "Second")
        assert (first.rank, second.rank) == (1, None)
        assert ranks(await list_dashboards(client, site.site_id)) == {"First": 1, "Second": None}

    async def test_ranking_sets_every_rank_and_keeps_order_and_versions(self, client):
        site = await create_site(client)
        first = await create_dashboard(client, site.site_id, "First")
        second = await create_dashboard(client, site.site_id, "Second")
        third = await create_dashboard(client, site.site_id, "Third")
        response = await rank(client, site.site_id, [third.id, first.id])
        assert response.status_code == 200, response.text
        returned = DASHBOARD_LIST.validate_python(response.json())
        assert [dashboard.id for dashboard in returned] == [
            first.id,
            second.id,
            third.id,
        ]  # tab order
        assert ranks(returned) == {"First": 2, "Second": None, "Third": 1}
        assert [dashboard.version for dashboard in returned] == [1, 1, 1]
        assert ranks(await list_dashboards(client, site.site_id)) == {
            "First": 2,
            "Second": None,
            "Third": 1,
        }

    async def test_an_empty_ranking_unranks_all(self, client):
        site = await create_site(client)
        await create_dashboard(client, site.site_id, "First")
        response = await rank(client, site.site_id, [])
        assert response.status_code == 200, response.text
        assert ranks(await list_dashboards(client, site.site_id)) == {"First": None}

    async def test_at_most_five_each_once(self, client):
        site = await create_site(client)
        dashboards = [
            await create_dashboard(client, site.site_id, f"D{index}") for index in range(6)
        ]
        too_many = await client.put(
            dashboards_url(site.site_id, "/ranking"),
            json={"dashboard_ids": [dashboard.id for dashboard in dashboards]},
        )
        assert too_many.status_code == 422
        twice = await rank(client, site.site_id, [dashboards[0].id, dashboards[0].id])
        assert error_of(twice, 400).error == "ValidationError"
        five = await rank(
            client, site.site_id, [dashboard.id for dashboard in reversed(dashboards[1:])]
        )
        assert five.status_code == 200, five.text
        assert ranks(DASHBOARD_LIST.validate_python(five.json())) == {
            "D0": None,
            "D1": 5,
            "D2": 4,
            "D3": 3,
            "D4": 2,
            "D5": 1,
        }

    async def test_ranking_is_per_site(self, client):
        site = await create_site(client)
        other_site = await create_site(client, name="Other Site")
        dashboard = await create_dashboard(client, site.site_id, "Overview")
        other = await create_dashboard(client, other_site.site_id, "Overview")
        assert other.rank == 1
        assert error_of(await rank(client, site.site_id, [other.id]), 404).error == "NotFoundError"
        assert error_of(await rank(client, 987654, [dashboard.id]), 404).error == "NotFoundError"
        assert ranks(await list_dashboards(client, site.site_id)) == {"Overview": 1}
        assert ranks(await list_dashboards(client, other_site.site_id)) == {"Overview": 1}

    async def test_deleting_a_ranked_dashboard_moves_the_later_ones_up(self, client):
        site = await create_site(client)
        first = await create_dashboard(client, site.site_id, "First")
        second = await create_dashboard(client, site.site_id, "Second")
        third = await create_dashboard(client, site.site_id, "Third")
        await create_dashboard(client, site.site_id, "Unranked")
        assert (
            await rank(client, site.site_id, [first.id, second.id, third.id])
        ).status_code == 200
        response = await client.delete(dashboards_url(site.site_id, f"/{first.id}"))
        assert response.status_code == 200, response.text
        assert ranks(await list_dashboards(client, site.site_id)) == {
            "Second": 1,
            "Third": 2,
            "Unranked": None,
        }


class TestPanelTypes:
    async def test_lists_every_panel_type_with_its_rules(self, client: AsyncClient):
        response = await client.get("/api/site-dashboards/panel-types")
        assert response.status_code == 200, response.text
        specs = {spec.type: spec for spec in PANEL_TYPE_LIST.validate_python(response.json())}
        assert "timeseries" in specs and "data_freshness" in specs
        histogram = specs["histogram"]
        assert histogram.targets is not None and histogram.targets.accepts == "measured_point"
        assert specs["text"].targets is None
