"""
Unit tests for reports.scheduling (the report_schedule_dispatch job), with the repositories and
data source in memory.

Guards that each due schedule is advanced to its next occurrence after now (missed ones are
skipped, never queued one by one), then queues one report whose window is resolved at the
occurrence's time (not dispatch time), carrying its template and schedule, and prunes its old
reports; that a schedule another worker advanced first is not queued twice; that a site that is
gone only advances; that a template that no longer fits its site records a failed report with
the reason; and that one schedule failing to dispatch (a database error) doesn't stop the others.
"""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from reports.cadence import next_run_time
from reports.scheduling import dispatch_due_schedules
from schemas.reports import (
    CalendarWindow,
    KpiBlock,
    PointStatKpi,
    ReportDefinition,
    TextBlock,
)
from schemas.reports.internal import DueSchedule, ReportSiteContext
from schemas.reports.schedules import DailyCadence
from unit.reports.fake_data_source import FakeReportDataSource
from unit.reports.fake_repositories import FakeRunRepository, FakeScheduleRepository
from unit.reports.report_fixtures import site_context
from unit.site_fixtures import SITE_ID

PACIFIC = ZoneInfo("America/Los_Angeles")
DAILY_AT_SIX = DailyCadence(kind="daily", time="06:00")
# 06:00 in Los Angeles (PDT) on 2026-10-14 is 13:00 UTC.
DUE_AT = datetime(2026, 10, 14, 13, 0, tzinfo=UTC)
YESTERDAY = CalendarWindow(kind="calendar", period="day", offset=-1)


def pacific_site() -> ReportSiteContext:
    site = site_context()
    return site.model_copy(update={"site": site.site.model_copy(update={"timezone": "America/Los_Angeles"})})


def due_schedule(schedule_id: int, definition: ReportDefinition | None = None, due_at: datetime = DUE_AT) -> DueSchedule:
    return DueSchedule(
        schedule_id=schedule_id, site_id=SITE_ID, template_id=40 + schedule_id, template_name=f"daily {schedule_id}",
        template_version=3,
        definition=definition or ReportDefinition(window=YESTERDAY, blocks=[TextBlock(kind="text", id="intro", body="x")]),
        cadence=DAILY_AT_SIX, keep_last=7, keep_days=None, due_at=due_at,
    )


def install(
    monkeypatch: pytest.MonkeyPatch, schedules: FakeScheduleRepository
) -> tuple[FakeScheduleRepository, FakeRunRepository]:
    return schedules.install(monkeypatch), FakeRunRepository().install(monkeypatch)


class TestDispatch:
    async def test_queues_the_report_for_the_occurrence_and_prunes(self, monkeypatch: pytest.MonkeyPatch):
        schedules, runs = install(monkeypatch, FakeScheduleRepository([due_schedule(1)]))
        now = DUE_AT + timedelta(seconds=20)

        assert await dispatch_due_schedules(FakeReportDataSource(site=pacific_site()), clock=lambda: now) == 1

        assert schedules.advanced == [(1, DUE_AT, next_run_time(DAILY_AT_SIX, PACIFIC, now))]
        (inserted,) = runs.inserted
        # "Yesterday" in Los Angeles: 2026-10-13 00:00 to 2026-10-14 00:00 PDT.
        assert (inserted.window_start, inserted.window_end) == (
            datetime(2026, 10, 13, 7, 0, tzinfo=UTC), datetime(2026, 10, 14, 7, 0, tzinfo=UTC),
        )
        assert (inserted.trigger, inserted.schedule_id, inserted.template_id, inserted.template_version) == ("schedule", 1, 41, 3)
        assert inserted.name == "daily 1" and inserted.failed_error is None
        assert schedules.pruned == [(1, 7, None)]

    async def test_a_late_dispatch_reports_on_the_occurrence_and_skips_missed_ones(self, monkeypatch: pytest.MonkeyPatch):
        schedules, runs = install(monkeypatch, FakeScheduleRepository([due_schedule(1)]))
        three_days_late = DUE_AT + timedelta(days=3, hours=2)

        assert await dispatch_due_schedules(FakeReportDataSource(site=pacific_site()), clock=lambda: three_days_late) == 1

        (_, _, next_run_at) = schedules.advanced[0]
        assert next_run_at is not None and next_run_at > three_days_late
        assert next_run_at - three_days_late < timedelta(days=1)
        assert runs.inserted[0].window_end == datetime(2026, 10, 14, 7, 0, tzinfo=UTC)
        assert len(runs.inserted) == 1

    async def test_a_schedule_another_worker_took_is_not_queued(self, monkeypatch: pytest.MonkeyPatch):
        schedules, runs = install(monkeypatch, FakeScheduleRepository([due_schedule(1)], taken_by_another_worker={1}))

        assert await dispatch_due_schedules(FakeReportDataSource(site=pacific_site()), clock=lambda: DUE_AT) == 0
        assert runs.inserted == [] and schedules.pruned == []

    async def test_a_gone_site_only_advances(self, monkeypatch: pytest.MonkeyPatch):
        schedules, runs = install(monkeypatch, FakeScheduleRepository([due_schedule(1)]))

        await dispatch_due_schedules(FakeReportDataSource(site=None), clock=lambda: DUE_AT)

        assert [advanced[0] for advanced in schedules.advanced] == [1]
        assert runs.inserted == [] and schedules.pruned == []


class TestFailures:
    async def test_a_template_that_no_longer_fits_records_a_failed_report(self, monkeypatch: pytest.MonkeyPatch):
        missing_point = ReportDefinition(window=YESTERDAY, blocks=[
            KpiBlock(kind="kpi", id="kpis", items=[PointStatKpi(source="point_stat", point_id=999, stat="max")]),
        ])
        _, runs = install(monkeypatch, FakeScheduleRepository([due_schedule(1, missing_point)]))

        assert await dispatch_due_schedules(FakeReportDataSource(site=pacific_site()), clock=lambda: DUE_AT) == 1

        (inserted,) = runs.inserted
        assert inserted.failed_error is not None
        assert inserted.failed_error.startswith("The template no longer fits the site: ")

    async def test_one_schedule_failing_does_not_stop_the_others(self, monkeypatch: pytest.MonkeyPatch):
        _, runs = install(monkeypatch, FakeScheduleRepository([due_schedule(1), due_schedule(2)]))
        runs.failing_insert_schedule_ids = {1}

        assert await dispatch_due_schedules(FakeReportDataSource(site=pacific_site()), clock=lambda: DUE_AT) == 1
        assert [inserted.schedule_id for inserted in runs.inserted] == [2]
