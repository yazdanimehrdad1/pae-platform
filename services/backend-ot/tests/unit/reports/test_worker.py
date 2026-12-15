"""
Unit tests for reports.worker (the report_worker job), with the run repository and data source
in memory.

Guards that the worker first fails runs interrupted mid-generation (older than REPORT_RUN_STALE_AFTER),
then generates at most `max_runs` queued runs in claim order and stops when the queue is empty;
that a generated run is stored as its snapshot; and that a run whose site is gone, or whose
generation raises (the database erroring), is stored as failed without stopping the next run.
A database failure while claiming propagates (the job logs it and runs again next time).
"""

from datetime import UTC, datetime

import pytest

from constants.reports import REPORT_RUN_STALE_AFTER
from reports.worker import execute_run, process_queued_runs
from schemas.reports import ReportDefinition, RollingWindow, TextBlock
from schemas.reports.api import ReportRunResponse
from schemas.reports.internal import ReportSiteContext
from unit.reports.fake_data_source import FakeReportDataSource
from unit.reports.fake_repositories import FakeRunRepository
from unit.reports.report_fixtures import WINDOW_END, WINDOW_START, site_context
from unit.site_fixtures import SITE_ID

NOW = datetime(2026, 10, 14, 7, 5, tzinfo=UTC)


def clock() -> datetime:
    return NOW


def queued_run(run_id: int) -> ReportRunResponse:
    return ReportRunResponse(
        id=run_id, site_id=SITE_ID, name=f"report {run_id}", status="running", trigger="manual",
        window_start=WINDOW_START, window_end=WINDOW_END, requested_at=NOW,
        definition=ReportDefinition(
            window=RollingWindow(kind="rolling", duration="1D"),
            blocks=[TextBlock(kind="text", id="intro", body="{site_name}")],
        ),
    )


class SiteContextDownDataSource(FakeReportDataSource):
    """Reading the site fails (the database errored)."""

    async def get_site_context(self, site_id: int) -> ReportSiteContext | None:
        raise ConnectionError("database unavailable")


class TestProcessQueuedRuns:
    async def test_generates_queued_runs_in_order_and_stops_when_empty(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository([queued_run(1), queued_run(2)]).install(monkeypatch)

        assert await process_queued_runs(FakeReportDataSource(site=site_context()), clock=clock) == 2

        assert [finished.run_id for finished in runs.finished] == [1, 2]
        assert all(finished.result is not None and finished.error is None for finished in runs.finished)
        first_result = runs.finished[0].result
        assert first_result is not None and first_result.blocks[0].block_id == "intro"
        assert (first_result.window_start, first_result.window_end, first_result.generated_at) == (WINDOW_START, WINDOW_END, NOW)

    async def test_generates_at_most_max_runs(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository([queued_run(1), queued_run(2), queued_run(3)]).install(monkeypatch)

        assert await process_queued_runs(FakeReportDataSource(site=site_context()), max_runs=2, clock=clock) == 2
        assert runs.queue == [3]

    async def test_fails_stale_runs_first(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository(stale_count=2).install(monkeypatch)

        assert await process_queued_runs(FakeReportDataSource(site=site_context()), clock=clock) == 0
        assert runs.stale_cutoffs == [NOW - REPORT_RUN_STALE_AFTER]

    async def test_a_failing_run_does_not_stop_the_next(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository([queued_run(1), queued_run(2)]).install(monkeypatch)

        assert await process_queued_runs(SiteContextDownDataSource(), clock=clock) == 2
        assert [(finished.run_id, finished.error) for finished in runs.finished] == [
            (1, "Report generation failed"), (2, "Report generation failed"),
        ]

    async def test_a_database_error_while_claiming_propagates(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository([queued_run(1)]).install(monkeypatch)
        runs.claim_error = ConnectionError("database unavailable")

        with pytest.raises(ConnectionError):
            await process_queued_runs(FakeReportDataSource(site=site_context()), clock=clock)
        assert runs.finished == []


class TestExecuteRun:
    async def test_a_run_of_a_deleted_site_fails_with_the_reason(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository([queued_run(1)]).install(monkeypatch)

        await execute_run(1, FakeReportDataSource(site=None), clock)

        assert [(finished.run_id, finished.result, finished.error) for finished in runs.finished] == [
            (1, None, f"Site {SITE_ID} no longer exists"),
        ]

    async def test_a_vanished_run_is_skipped(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository().install(monkeypatch)

        await execute_run(99, FakeReportDataSource(site=site_context()), clock)

        assert runs.finished == []

    async def test_an_error_is_stored_not_raised_and_hides_internals(self, monkeypatch: pytest.MonkeyPatch):
        runs = FakeRunRepository([queued_run(1)]).install(monkeypatch)

        await execute_run(1, SiteContextDownDataSource(), clock)

        assert [(finished.run_id, finished.error) for finished in runs.finished] == [(1, "Report generation failed")]
        assert runs.finished[0].finished_at == NOW
