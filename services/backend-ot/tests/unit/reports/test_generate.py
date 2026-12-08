"""
Unit tests for reports.generate (generate_snapshot), against an in-memory data source.

Guards that a snapshot carries the site, its time zone, the window and the definition it was
generated from, has one result per block in the definition's order, and that one failing block
(a site function erroring) is stored as that block's error while the rest still generate.
"""

from datetime import UTC, datetime

from pydantic import BaseModel

from reports.generate import generate_snapshot
from schemas.reports import (
    KpiBlock,
    KpiResult,
    ReportDefinition,
    RollingWindow,
    SiteFunctionKpi,
    TextBlock,
    TextResult,
)
from schemas.reports.internal import PointStatValues
from unit.reports.fake_data_source import FakeReportDataSource
from unit.reports.report_fixtures import WINDOW_END, WINDOW_START, site_context
from utils.exceptions import AppError

GENERATED_AT = datetime(2026, 10, 14, 7, 5, tzinfo=UTC)


class EnergySummary(BaseModel):
    energy_kwh: float


def definition(*blocks: TextBlock | KpiBlock) -> ReportDefinition:
    return ReportDefinition(window=RollingWindow(kind="rolling", duration="1D"), blocks=list(blocks))


ENERGY_KPI = KpiBlock(kind="kpi", id="energy", items=[
    SiteFunctionKpi(source="site_function", function="site-energy-summary", field="energy_kwh"),
])


class TestSnapshot:
    async def test_carries_the_site_window_and_definition(self):
        site = site_context()
        site = site.model_copy(update={"site": site.site.model_copy(update={"timezone": "America/Los_Angeles"})})
        report = definition(TextBlock(kind="text", id="intro", body="{site_name}"))

        snapshot = await generate_snapshot(report, site, WINDOW_START, WINDOW_END, GENERATED_AT, FakeReportDataSource())

        assert (snapshot.site_id, snapshot.site_name, snapshot.timezone) == (site.site.site_id, "Site", "America/Los_Angeles")
        assert (snapshot.window_start, snapshot.window_end, snapshot.generated_at) == (WINDOW_START, WINDOW_END, GENERATED_AT)
        assert snapshot.definition == report

    async def test_one_result_per_block_in_order(self):
        data_source = FakeReportDataSource(function_results={"site-energy-summary": EnergySummary(energy_kwh=12.5)})
        report = definition(TextBlock(kind="text", id="intro", body="hello"), ENERGY_KPI, TextBlock(kind="text", id="outro", body="bye"))

        snapshot = await generate_snapshot(report, site_context(), WINDOW_START, WINDOW_END, GENERATED_AT, data_source)

        assert [result.block_id for result in snapshot.blocks] == ["intro", "energy", "outro"]
        assert all(result.error is None for result in snapshot.blocks)


class StatsDownDataSource(FakeReportDataSource):
    """Point statistics fail (the database errored)."""

    async def get_point_stats(
        self, site_id: int, point_ids: list[int], start: datetime, end: datetime, bucket: str, site_timezone: str
    ) -> list[PointStatValues]:
        raise ConnectionError("database unavailable")


class TestFailingBlock:
    async def test_a_failing_block_carries_its_error_and_the_rest_still_generate(self):
        report = definition(
            TextBlock(kind="text", id="peak", body="Peak {point:11.max}"), TextBlock(kind="text", id="outro", body="{site_name}")
        )

        snapshot = await generate_snapshot(report, site_context(), WINDOW_START, WINDOW_END, GENERATED_AT, StatsDownDataSource())

        peak, outro = snapshot.blocks
        assert isinstance(peak, TextResult) and peak.error is not None and peak.body == ""
        assert isinstance(outro, TextResult) and outro.error is None and outro.body == "Site"

    async def test_a_failing_kpi_item_does_not_fail_the_report(self):
        data_source = FakeReportDataSource(function_results={"site-energy-summary": AppError("function crashed")})
        report = definition(ENERGY_KPI, TextBlock(kind="text", id="outro", body="{site_name}"))

        snapshot = await generate_snapshot(report, site_context(), WINDOW_START, WINDOW_END, GENERATED_AT, data_source)

        energy, outro = snapshot.blocks
        assert isinstance(energy, KpiResult) and energy.items[0].value is None and energy.items[0].error is not None
        assert isinstance(outro, TextResult) and outro.error is None and outro.body == "Site"
