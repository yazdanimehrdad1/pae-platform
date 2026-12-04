"""
Integration tests for /api/device-point-readings/heatmap and /histogram.

Guards the aggregates dashboards' heatmap and histogram panels show, computed in Postgres from
every stored reading: hourly averages by local day and hour (the requested zone, else the site's),
a linked point aggregated from its source x scale_factor, histogram buckets shared by all points
(the given edges or all readings' range, the top edge in the last bucket, readings outside
counted as below/above), and the errors: an unknown site or point is 404, a status point 400, and
a missing window, too many points or min >= max 422.
"""

from datetime import UTC, date, datetime, timedelta

import asyncpg
from httpx import AsyncClient

from integration.factories import (
    create_device,
    create_linked_bess,
    create_site,
    insert_readings,
    point_request,
    upsert_points,
)
from schemas.api_models import DevicePointResponse, HeatmapResponse, HistogramResponse

BASE_TIME = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
WINDOW = {
    "start_time": (BASE_TIME - timedelta(hours=1)).isoformat(),
    "end_time": (BASE_TIME + timedelta(hours=3)).isoformat(),
}


def heatmap_url(site_id: int) -> str:
    return f"/api/device-point-readings/heatmap/site/{site_id}"


def histogram_url(site_id: int) -> str:
    return f"/api/device-point-readings/histogram/site/{site_id}"


async def arrange_points(
    client: AsyncClient, timezone: str = "UTC"
) -> tuple[int, DevicePointResponse, DevicePointResponse, DevicePointResponse]:
    """A site with two measured points and an enum point, no readings yet."""
    site = await create_site(client, timezone=timezone)
    device = await create_device(client, site.site_id)
    power, voltage, state = await upsert_points(client, site.site_id, device.device_id, [
        point_request(name="active_power", address=100, point_class="ANALOG"),
        point_request(name="voltage", address=110, point_class="ANALOG"),
        point_request(name="state", address=120, size=1, data_type="enum16", enum_detail={"0": "OFF", "1": "ON"}),
    ])
    return site.site_id, power, voltage, state


async def get_heatmap(client: AsyncClient, site_id: int, **params: str | int) -> HeatmapResponse:
    response = await client.get(heatmap_url(site_id), params=params)
    assert response.status_code == 200, response.text
    return HeatmapResponse.model_validate(response.json())


async def get_histogram(client: AsyncClient, site_id: int, **params: str | int | float) -> HistogramResponse:
    response = await client.get(histogram_url(site_id), params=params)
    assert response.status_code == 200, response.text
    return HistogramResponse.model_validate(response.json())


class TestHeatmap:
    async def test_averages_each_local_hour(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, power, _voltage, _state = await arrange_points(client)
        await insert_readings(db, power, [
            (BASE_TIME, 10.0),
            (BASE_TIME + timedelta(minutes=30), 30.0),
            (BASE_TIME + timedelta(hours=1, minutes=15), 50.0),
        ])
        heatmap = await get_heatmap(client, site_id, point_id=power.id, tz="America/Los_Angeles", **WINDOW)
        assert heatmap.tz == "America/Los_Angeles"
        assert [(cell.day, cell.hour, cell.avg, cell.count) for cell in heatmap.cells] == [
            (date(2026, 1, 15), 4, 20.0, 2),
            (date(2026, 1, 15), 5, 50.0, 1),
        ]

    async def test_defaults_to_the_sites_time_zone(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, power, _voltage, _state = await arrange_points(client, timezone="Asia/Tokyo")
        await insert_readings(db, power, [(BASE_TIME, 10.0)])
        heatmap = await get_heatmap(client, site_id, point_id=power.id, **WINDOW)
        assert heatmap.tz == "Asia/Tokyo"
        assert [(cell.day, cell.hour) for cell in heatmap.cells] == [(date(2026, 1, 15), 21)]

    async def test_readings_outside_the_window_are_left_out(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, power, _voltage, _state = await arrange_points(client)
        await insert_readings(db, power, [(BASE_TIME - timedelta(days=1), 99.0), (BASE_TIME, 10.0)])
        heatmap = await get_heatmap(client, site_id, point_id=power.id, **WINDOW)
        assert [cell.avg for cell in heatmap.cells] == [10.0]

    async def test_a_linked_point_averages_its_source_scaled(self, client: AsyncClient, db: asyncpg.Connection):
        bess = await create_linked_bess(client)
        await insert_readings(db, bess.power, [(BASE_TIME, 1000.0), (BASE_TIME + timedelta(minutes=1), 3000.0)])
        heatmap = await get_heatmap(client, bess.site_id, point_id=bess.active_power.id, **WINDOW)
        assert [(cell.avg, cell.count) for cell in heatmap.cells] == [(2.0, 2)]


class TestHistogram:
    async def test_buckets_span_all_readings(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, power, _voltage, _state = await arrange_points(client)
        await insert_readings(db, power, [(BASE_TIME + timedelta(minutes=value), float(value)) for value in range(10)])
        histogram = await get_histogram(client, site_id, point_ids=str(power.id), bins=5, **WINDOW)
        assert (histogram.min, histogram.max, histogram.bin_width) == (0.0, 9.0, 1.8)
        (counts,) = histogram.points
        assert (counts.counts, counts.below, counts.above, counts.total) == ([2, 2, 2, 2, 2], 0, 0, 10)

    async def test_given_edges_count_the_rest_below_and_above(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, power, _voltage, _state = await arrange_points(client)
        await insert_readings(db, power, [(BASE_TIME + timedelta(minutes=value), float(value)) for value in range(10)])
        histogram = await get_histogram(client, site_id, point_ids=str(power.id), bins=5, min=2, max=7, **WINDOW)
        assert histogram.bin_width == 1.0
        (counts,) = histogram.points
        # 2..6 one per bucket, 7 (the top edge) in the last; 0, 1 below; 8, 9 above
        assert (counts.counts, counts.below, counts.above, counts.total) == ([1, 1, 1, 1, 2], 2, 2, 10)

    async def test_points_share_the_buckets(self, client: AsyncClient, db: asyncpg.Connection):
        site_id, power, voltage, _state = await arrange_points(client)
        await insert_readings(db, power, [(BASE_TIME + timedelta(minutes=value), float(value)) for value in range(5)])
        await insert_readings(db, voltage, [(BASE_TIME + timedelta(minutes=value), 10.0 + value) for value in range(5)])
        histogram = await get_histogram(client, site_id, point_ids=f"{power.id},{voltage.id}", bins=5, **WINDOW)
        assert (histogram.min, histogram.max) == (0.0, 14.0)
        # one range over both points (bucket width 2.8): 0..4 fill the low buckets, 10..14 the high ones
        assert [(counts.point_id, counts.counts) for counts in histogram.points] == [
            (power.id, [3, 2, 0, 0, 0]),
            (voltage.id, [0, 0, 0, 2, 3]),
        ]

    async def test_no_readings_no_edges(self, client: AsyncClient):
        site_id, power, _voltage, _state = await arrange_points(client)
        histogram = await get_histogram(client, site_id, point_ids=str(power.id), bins=5, **WINDOW)
        assert (histogram.min, histogram.max, histogram.bin_width) == (None, None, None)
        assert histogram.points[0].counts == [0] * 5


class TestErrors:
    async def test_unknown_site_or_point_is_404(self, client: AsyncClient):
        site_id, _power, _voltage, _state = await arrange_points(client)
        assert (await client.get(heatmap_url(999_999), params={"point_id": 1, **WINDOW})).status_code == 404
        assert (await client.get(heatmap_url(site_id), params={"point_id": 999_999, **WINDOW})).status_code == 404
        assert (await client.get(histogram_url(site_id), params={"point_ids": "999999", **WINDOW})).status_code == 404

    async def test_a_status_point_is_400(self, client: AsyncClient):
        site_id, _power, _voltage, state = await arrange_points(client)
        response = await client.get(heatmap_url(site_id), params={"point_id": state.id, **WINDOW})
        assert response.status_code == 400
        assert "status point" in response.json()["detail"]["message"]

    async def test_bad_queries_are_422(self, client: AsyncClient):
        site_id, power, _voltage, _state = await arrange_points(client)
        assert (await client.get(heatmap_url(site_id), params={"point_id": power.id})).status_code == 422
        too_many = ",".join([str(power.id)] * 5)
        assert (await client.get(histogram_url(site_id), params={"point_ids": too_many, **WINDOW})).status_code == 422
        bad_edges = {"point_ids": str(power.id), "min": 5, "max": 5, **WINDOW}
        assert (await client.get(histogram_url(site_id), params=bad_edges)).status_code == 422
        assert (await client.get(histogram_url(site_id), params={"point_ids": str(power.id), "bins": 2, **WINDOW})).status_code == 422
