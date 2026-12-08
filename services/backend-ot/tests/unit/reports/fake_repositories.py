"""In-memory stand-ins for reports.repository and reports.schedule_repository (the DB wrappers the
worker and the schedule dispatch use), installed with monkeypatch. They record what was asked."""

from datetime import datetime

import pytest

from reports import repository, schedule_repository
from schemas.reports import ReportDefinition, ReportSnapshot
from schemas.reports.api import ReportRunResponse, ReportRunTrigger
from schemas.reports.internal import DueSchedule


class FinishedRun:
    def __init__(self, run_id: int, finished_at: datetime, result: ReportSnapshot | None, error: str | None) -> None:
        self.run_id = run_id
        self.finished_at = finished_at
        self.result = result
        self.error = error


class InsertedRun:
    def __init__(
        self, site_id: int, name: str, definition: ReportDefinition, window_start: datetime, window_end: datetime,
        trigger: ReportRunTrigger, template_id: int | None, template_version: int | None, schedule_id: int | None,
        failed_error: str | None,
    ) -> None:
        self.site_id = site_id
        self.name = name
        self.definition = definition
        self.window_start = window_start
        self.window_end = window_end
        self.trigger = trigger
        self.template_id = template_id
        self.template_version = template_version
        self.schedule_id = schedule_id
        self.failed_error = failed_error


class FakeRunRepository:
    """Queued runs are claimed in order. `claim_error` simulates the DB failing on a claim, and
    `failing_insert_schedule_ids` on inserting a run for those schedules."""

    def __init__(self, runs: list[ReportRunResponse] | None = None, stale_count: int = 0) -> None:
        self.runs = {run.id: run for run in runs or []}
        self.queue = [run.id for run in runs or []]
        self.stale_count = stale_count
        self.stale_cutoffs: list[datetime] = []
        self.finished: list[FinishedRun] = []
        self.inserted: list[InsertedRun] = []
        self.claim_error: Exception | None = None
        self.failing_insert_schedule_ids: set[int] = set()

    async def fail_stale_runs(self, started_before: datetime, now: datetime) -> int:
        self.stale_cutoffs.append(started_before)
        return self.stale_count

    async def claim_next_queued_run(self, now: datetime) -> int | None:
        if self.claim_error is not None:
            raise self.claim_error
        return self.queue.pop(0) if self.queue else None

    async def get_run_by_id(self, run_id: int) -> ReportRunResponse | None:
        return self.runs.get(run_id)

    async def finish_run(
        self, run_id: int, now: datetime, result: ReportSnapshot | None = None, error: str | None = None
    ) -> None:
        self.finished.append(FinishedRun(run_id, now, result, error))

    async def insert_run(
        self, site_id: int, name: str, definition: ReportDefinition, window_start: datetime, window_end: datetime,
        trigger: ReportRunTrigger, template_id: int | None = None, template_version: int | None = None,
        schedule_id: int | None = None, failed_error: str | None = None,
    ) -> None:
        if schedule_id in self.failing_insert_schedule_ids:
            raise ConnectionError("database unavailable")
        self.inserted.append(InsertedRun(
            site_id, name, definition, window_start, window_end, trigger, template_id, template_version,
            schedule_id, failed_error,
        ))

    def install(self, monkeypatch: pytest.MonkeyPatch) -> "FakeRunRepository":
        for name in ("fail_stale_runs", "claim_next_queued_run", "get_run_by_id", "finish_run", "insert_run"):
            monkeypatch.setattr(repository, name, getattr(self, name))
        return self


class FakeScheduleRepository:
    """Due schedules; `taken_by_another_worker` lists schedule ids another worker advances first."""

    def __init__(self, due: list[DueSchedule], taken_by_another_worker: set[int] | None = None) -> None:
        self.due = due
        self.taken_by_another_worker = taken_by_another_worker or set()
        self.advanced: list[tuple[int, datetime, datetime | None]] = []
        self.pruned: list[tuple[int, int | None, int | None]] = []

    async def list_due_schedules(self, now: datetime) -> list[DueSchedule]:
        return self.due

    async def advance_schedule(self, schedule_id: int, due_at: datetime, next_run_at: datetime | None) -> bool:
        if schedule_id in self.taken_by_another_worker:
            return False
        self.advanced.append((schedule_id, due_at, next_run_at))
        return True

    async def prune_schedule_runs(self, schedule_id: int, keep_last: int | None, keep_days: int | None, now: datetime) -> int:
        self.pruned.append((schedule_id, keep_last, keep_days))
        return 0

    def install(self, monkeypatch: pytest.MonkeyPatch) -> "FakeScheduleRepository":
        for name in ("list_due_schedules", "advance_schedule", "prune_schedule_runs"):
            monkeypatch.setattr(schedule_repository, name, getattr(self, name))
        return self
