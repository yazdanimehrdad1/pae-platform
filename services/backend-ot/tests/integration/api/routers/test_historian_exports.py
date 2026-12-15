"""
Integration tests for POST /api/historian-exports/site/{site_id}.

Guards the Historian export: one trend answers its CSV and several a zip of one CSV per trend,
each with every stored reading of its points in the window (not plot values), aligned by time,
in the site's time zone unless tz is given, a failed read as an empty cell; a linked point is
exported from its source like the timeseries endpoint returns it; and the errors: an unknown site
or a point not on the site is 404, an export over the reading budget 400, a bad window 422.
"""

import csv
import io
import zipfile
from datetime import UTC, datetime, timedelta

import asyncpg
import pytest
from httpx import AsyncClient

import api.controllers.historian_exports as historian_exports_controller
from integration.factories import (
    create_device,
    create_linked_bess,
    create_site,
    insert_reading,
    insert_readings,
    point_request,
    upsert_points,
)
from schemas.api_models import DevicePointResponse, HistorianExportRequest, HistorianExportTrend
from schemas.tests_models import ApiErrorResponse

T0 = datetime(2026, 12, 13, 18, 0, tzinfo=UTC)
WINDOW_START = T0 - timedelta(minutes=5)
WINDOW_END = T0 + timedelta(minutes=5)


def export_url(site_id: int) -> str:
    return f"/api/historian-exports/site/{site_id}"


def export_body(trends: list[HistorianExportTrend], **fields: object) -> dict[str, object]:
    request = HistorianExportRequest.model_validate(
        {
            "trends": [trend.model_dump() for trend in trends],
            "start_time": WINDOW_START,
            "end_time": WINDOW_END,
        }
        | fields
    )
    return request.model_dump(mode="json", exclude_none=True)


def rows_of(content: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(content)))


async def arrange_site(
    client: AsyncClient, timezone: str = "America/Los_Angeles", site_name: str = "Site A"
) -> tuple[int, DevicePointResponse, DevicePointResponse]:
    """A site with a battery device of two points, no readings yet."""
    site = await create_site(client, name=site_name, timezone=timezone)
    device = await create_device(client, site.site_id, name="Battery")
    soc, power = await upsert_points(
        client,
        site.site_id,
        device.device_id,
        [
            point_request(name="SOC", address=100, unit="%"),
            point_request(name="Power", address=110, unit="kW"),
        ],
    )
    return site.site_id, soc, power


class TestOneTrend:
    async def test_csv_of_every_reading_aligned_by_time_in_the_site_zone(
        self, client: AsyncClient, db: asyncpg.Connection
    ):
        site_id, soc, power = await arrange_site(client)
        await insert_reading(db, soc, T0, 50, 50.0)
        await insert_reading(db, soc, T0 + timedelta(seconds=10), 51, 51.0)
        await insert_reading(db, power, T0 + timedelta(seconds=10), None, None)  # a failed read
        await insert_reading(db, power, T0 + timedelta(seconds=20), -12, -12.5)
        await insert_reading(db, soc, T0 + timedelta(hours=1), 99, 99.0)  # after the window

        trend = HistorianExportTrend(name="Battery trend", point_ids=[soc.id, power.id])
        response = await client.post(export_url(site_id), json=export_body([trend]))

        assert response.status_code == 200, response.text
        assert response.headers["content-type"].startswith("text/csv")
        assert response.headers["content-disposition"] == (
            'attachment; filename="Site_A-Battery_trend-2026-12-13.csv"'
        )
        assert rows_of(response.text) == [
            ["timestamp (America/Los_Angeles)", "Battery / SOC (%)", "Battery / Power (kW)"],
            ["2026-12-13 10:00:00-08:00", "50.0", ""],
            ["2026-12-13 10:00:10-08:00", "51.0", ""],
            ["2026-12-13 10:00:20-08:00", "", "-12.5"],
        ]

    async def test_tz_overrides_the_site_zone(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, soc, _ = await arrange_site(client)
        await insert_reading(db, soc, T0, 50, 50.0)

        trend = HistorianExportTrend(name="SOC", point_ids=[soc.id])
        response = await client.post(export_url(site_id), json=export_body([trend], tz="UTC"))

        assert response.status_code == 200, response.text
        assert rows_of(response.text)[1:] == [["2026-12-13 18:00:00+00:00", "50.0"]]

    async def test_every_reading_of_a_long_window_not_plot_values(
        self, client: AsyncClient, db: asyncpg.Connection
    ):
        site_id, soc, _ = await arrange_site(client, timezone="UTC")
        start = T0 - timedelta(days=3)
        await insert_readings(
            db,
            soc,
            [(start + timedelta(minutes=minute), float(minute)) for minute in range(3 * 24 * 60)],
        )

        trend = HistorianExportTrend(name="SOC", point_ids=[soc.id])
        response = await client.post(
            export_url(site_id), json=export_body([trend], start_time=start, end_time=T0)
        )

        assert response.status_code == 200, response.text
        assert len(rows_of(response.text)) == 1 + 3 * 24 * 60

    async def test_a_linked_point_is_exported_from_its_source(
        self, client: AsyncClient, db: asyncpg.Connection
    ):
        bess = await create_linked_bess(client)
        await insert_reading(db, bess.power, T0, 10_000, 10_000.0)  # W; the link is W -> kW

        trend = HistorianExportTrend(name="Linked", point_ids=[bess.active_power.id])
        response = await client.post(export_url(bess.site_id), json=export_body([trend], tz="UTC"))

        assert response.status_code == 200, response.text
        assert rows_of(response.text)[1:] == [["2026-12-13 18:00:00+00:00", "10.0"]]


class TestSeveralTrends:
    async def test_a_zip_with_one_csv_per_trend_in_order(
        self, client: AsyncClient, db: asyncpg.Connection
    ):
        site_id, soc, power = await arrange_site(client)
        await insert_reading(db, soc, T0, 50, 50.0)
        await insert_reading(db, power, T0, 7, 7.0)

        trends = [
            HistorianExportTrend(name="State of charge", point_ids=[soc.id]),
            HistorianExportTrend(name="Power", point_ids=[power.id, soc.id]),
        ]
        response = await client.post(export_url(site_id), json=export_body(trends))

        assert response.status_code == 200, response.text
        assert response.headers["content-type"] == "application/zip"
        assert response.headers["content-disposition"] == (
            'attachment; filename="Site_A-historian-2026-12-13.zip"'
        )
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            assert archive.namelist() == [
                "01-Site_A-State_of_charge-2026-12-13.csv",
                "02-Site_A-Power-2026-12-13.csv",
            ]
            power_rows = rows_of(archive.read("02-Site_A-Power-2026-12-13.csv").decode("utf-8"))
        assert power_rows == [
            ["timestamp (America/Los_Angeles)", "Battery / Power (kW)", "Battery / SOC (%)"],
            ["2026-12-13 10:00:00-08:00", "7.0", "50.0"],
        ]


class TestErrors:
    async def test_unknown_site_is_404(self, client: AsyncClient):
        trend = HistorianExportTrend(name="T", point_ids=[1])
        response = await client.post(export_url(999_999), json=export_body([trend]))
        assert response.status_code == 404
        ApiErrorResponse.model_validate(response.json())

    async def test_a_point_of_another_site_is_404(self, client: AsyncClient):
        site_id, soc, _ = await arrange_site(client)
        _, other_point, _ = await arrange_site(client, site_name="Site B")

        trend = HistorianExportTrend(name="T", point_ids=[soc.id, other_point.id])
        response = await client.post(export_url(site_id), json=export_body([trend]))

        assert response.status_code == 404
        error = ApiErrorResponse.model_validate(response.json())
        assert not isinstance(error.detail, str)
        assert str(other_point.id) in error.detail.message

    async def test_over_the_reading_budget_is_400(
        self, client: AsyncClient, db: asyncpg.Connection, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            historian_exports_controller, "HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT", 2
        )
        site_id, soc, power = await arrange_site(client)
        await insert_reading(db, soc, T0, 1, 1.0)
        await insert_reading(db, soc, T0 + timedelta(seconds=10), 2, 2.0)
        await insert_reading(db, power, T0, 3, 3.0)

        trend = HistorianExportTrend(name="T", point_ids=[soc.id, power.id])
        response = await client.post(export_url(site_id), json=export_body([trend]))

        assert response.status_code == 400
        error = ApiErrorResponse.model_validate(response.json())
        assert not isinstance(error.detail, str)
        assert "shorter window" in error.detail.message

    async def test_a_bad_window_is_422(self, client: AsyncClient):
        site_id, soc, _ = await arrange_site(client)
        trend = HistorianExportTrend(name="T", point_ids=[soc.id])
        valid = export_body([trend])

        response = await client.post(
            export_url(site_id), json=valid | {"end_time": valid["start_time"]}
        )

        assert response.status_code == 422
