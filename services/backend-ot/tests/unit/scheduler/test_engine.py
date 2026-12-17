"""Scheduler engine: job intervals (the alarm job runs on ALARM_EVALUATION_INTERVAL_SECONDS, not the poll interval), the start that waits for Redis, readiness, and non-overlapping jobs."""

import asyncio
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from apscheduler.triggers.interval import IntervalTrigger
from pydantic import ValidationError

import scheduler.engine as engine
from config import Settings
from constants.scheduler import (
    SCHEDULER_JOB_ID_AUDIT_EVENTS_PRUNE,
    SCHEDULER_START_RETRY_MAX_DELAY_SECONDS,
)
from scheduler.jobs import cron_job_prune_audit_events


class RecordedJob:
    def __init__(self, job_id: str, trigger: IntervalTrigger) -> None:
        self.job_id = job_id
        self.trigger = trigger


def _record_jobs(monkeypatch: pytest.MonkeyPatch) -> list[RecordedJob]:
    recorded: list[RecordedJob] = []

    def fake_add_job(job_func: Callable, trigger: Any, job_id: str, name: str | None = None, **kwargs: Any) -> None:
        recorded.append(RecordedJob(job_id, trigger))

    monkeypatch.setattr(engine, "add_job", fake_add_job)
    return recorded


class TestAlarmEvaluationInterval:
    def test_default_is_22_seconds(self) -> None:
        assert Settings().alarm_evaluation_interval_seconds == 22

    def test_env_overrides_it(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ALARM_EVALUATION_INTERVAL_SECONDS", "45")
        assert Settings().alarm_evaluation_interval_seconds == 45

    def test_rejects_zero(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ALARM_EVALUATION_INTERVAL_SECONDS", "0")
        with pytest.raises(ValidationError):
            Settings()

    def test_job_uses_alarm_interval_not_poll_interval(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(engine.settings, "alarm_evaluation_interval_seconds", 22)
        monkeypatch.setattr(engine.settings, "poll_interval_seconds", 10)
        recorded = _record_jobs(monkeypatch)

        engine._register_alarm_evaluation_job()

        (job,) = recorded
        assert job.job_id == "alarm_evaluation"
        assert isinstance(job.trigger, IntervalTrigger)
        assert job.trigger.interval == timedelta(seconds=22)

    def test_poll_job_keeps_poll_interval(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(engine.settings, "alarm_evaluation_interval_seconds", 22)
        monkeypatch.setattr(engine.settings, "poll_interval_seconds", 10)
        recorded = _record_jobs(monkeypatch)

        engine._register_modbus_polling_job()

        (job,) = recorded
        assert job.job_id == "modbus_poll"
        assert job.trigger.interval == timedelta(seconds=10)


# --- Starting the scheduler (scheduler.engine.start_scheduler) -------------------------------
# Invariant guarded: if Redis is down at startup the scheduler is not given up on for the life
# of the process: it retries in the background with backoff, and /readyz (scheduler_ready)
# reports it as not running until it starts. SCHEDULER_ENABLED=false counts as ready.


class RedisHealth:
    """Stands in for check_redis_health: answers from a list, then keeps the last answer."""

    def __init__(self, *answers: bool) -> None:
        self.answers = list(answers)

    async def __call__(self) -> bool:
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


@pytest.fixture
def scheduler_state(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Clean engine state; _start just records that it ran and marks the scheduler running."""
    started: list[str] = []
    monkeypatch.setattr(engine, "_scheduler", None)
    monkeypatch.setattr(engine, "_start_retry_task", None)
    monkeypatch.setattr(engine.settings, "scheduler_enabled", True)

    async def fake_start() -> None:
        started.append("started")
        engine._scheduler = object()  # type: ignore[assignment]

    monkeypatch.setattr(engine, "_start", fake_start)
    return started


@pytest.fixture
def recorded_sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Replaces the engine's sleeps (no real clock); still yields to the event loop."""
    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)
        await real_sleep(0)

    monkeypatch.setattr(engine.asyncio, "sleep", fake_sleep)
    return sleeps


class TestStartWithRedisUp:
    async def test_starts_at_once(self, monkeypatch: pytest.MonkeyPatch, scheduler_state: list[str]):
        monkeypatch.setattr(engine, "check_redis_health", RedisHealth(True))

        await engine.start_scheduler()

        assert scheduler_state == ["started"]
        assert engine._start_retry_task is None
        assert engine.scheduler_ready() is True


class TestStartWithRedisDown:
    async def test_not_ready_while_waiting_then_starts_when_redis_answers(
        self,
        monkeypatch: pytest.MonkeyPatch,
        scheduler_state: list[str],
        recorded_sleeps: list[float],
    ):
        monkeypatch.setattr(engine, "check_redis_health", RedisHealth(False, False, False, True))
        monkeypatch.setattr(engine.settings, "scheduler_leader_retry_interval", 5)

        await engine.start_scheduler()
        assert scheduler_state == []
        assert engine.scheduler_ready() is False

        retry_task = engine._start_retry_task
        assert retry_task is not None
        await retry_task

        assert scheduler_state == ["started"]
        assert engine.scheduler_ready() is True
        assert engine._start_retry_task is None
        assert recorded_sleeps == [5, 10, 20]  # exponential backoff

    async def test_backoff_is_capped(
        self,
        monkeypatch: pytest.MonkeyPatch,
        scheduler_state: list[str],
        recorded_sleeps: list[float],
    ):
        monkeypatch.setattr(engine, "check_redis_health", RedisHealth(*([False] * 8), True))
        monkeypatch.setattr(engine.settings, "scheduler_leader_retry_interval", 5)

        await engine.start_scheduler()
        assert engine._start_retry_task is not None
        await engine._start_retry_task

        assert max(recorded_sleeps) == SCHEDULER_START_RETRY_MAX_DELAY_SECONDS
        assert scheduler_state == ["started"]

    async def test_stopping_cancels_the_retry(
        self,
        monkeypatch: pytest.MonkeyPatch,
        scheduler_state: list[str],
        recorded_sleeps: list[float],
    ):
        monkeypatch.setattr(engine, "check_redis_health", RedisHealth(False))
        await engine.start_scheduler()
        retry_task = engine._start_retry_task
        assert retry_task is not None

        await engine.stop_scheduler()

        assert retry_task.cancelled()
        assert engine._start_retry_task is None
        assert scheduler_state == []


class TestSchedulerReady:
    def test_a_disabled_scheduler_counts_as_ready(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(engine.settings, "scheduler_enabled", False)
        monkeypatch.setattr(engine, "_scheduler", None)

        assert engine.scheduler_ready() is True

    def test_an_enabled_scheduler_that_is_not_running_is_not_ready(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(engine.settings, "scheduler_enabled", True)
        monkeypatch.setattr(engine, "_scheduler", None)

        assert engine.scheduler_ready() is False


class TestAuditEventsPruneJob:
    def test_runs_daily_and_soon_after_start(self, monkeypatch: pytest.MonkeyPatch) -> None:
        added: list[dict[str, Any]] = []

        def fake_add_job(job_func: Callable, trigger: Any, job_id: str, name: str | None = None, **kwargs: Any) -> None:
            added.append({"job_func": job_func, "trigger": trigger, "job_id": job_id, **kwargs})

        monkeypatch.setattr(engine, "add_job", fake_add_job)

        engine._register_audit_events_prune_job()

        (job,) = added
        assert job["job_id"] == SCHEDULER_JOB_ID_AUDIT_EVENTS_PRUNE == "audit_events_prune"
        assert job["job_func"] is cron_job_prune_audit_events
        assert isinstance(job["trigger"], IntervalTrigger)
        assert job["trigger"].interval == timedelta(hours=24)
        assert job["next_run_time"].tzinfo is not None

    def test_is_registered_with_the_other_jobs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        job_ids: list[str] = []

        def fake_add_job(job_func: Callable, trigger: Any, job_id: str, name: str | None = None, **kwargs: Any) -> None:
            job_ids.append(job_id)

        monkeypatch.setattr(engine, "add_job", fake_add_job)
        monkeypatch.setattr(engine, "_scheduler", object())

        engine.register_jobs()

        assert SCHEDULER_JOB_ID_AUDIT_EVENTS_PRUNE in job_ids


class TestJobsDoNotOverlapThemselves:
    def test_jobs_are_added_with_max_instances_one(self, monkeypatch: pytest.MonkeyPatch):
        added: list[dict[str, Any]] = []

        class RecordingScheduler:
            def add_job(self, func: Callable, **kwargs: Any) -> None:
                added.append(kwargs)

        monkeypatch.setattr(engine, "_scheduler", RecordingScheduler())

        async def job() -> None:
            pass

        engine.add_job(job, IntervalTrigger(seconds=10), job_id="modbus_poll")

        assert added[0]["max_instances"] == 1
