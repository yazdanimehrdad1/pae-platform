"""APScheduler engine initialization and lifecycle management.

The scheduler starts with the app. If Redis (needed for leader election) is unreachable at
startup, it keeps retrying in the background with backoff instead of giving up for the life of
the process; /readyz reports it as not running until it starts.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from cache.connection import check_redis_health
from config import settings
from constants.audit import AUDIT_EVENTS_PRUNE_INTERVAL_HOURS
from constants.scheduler import (
    SCHEDULER_JOB_ID_AUDIT_EVENTS_PRUNE,
    SCHEDULER_START_RETRY_MAX_DELAY_SECONDS,
)
from logger import get_logger
from reports.jobs import register_report_jobs
from scheduler.jobs import (
    cron_job_compute_profile_points_all_sites,
    cron_job_evaluate_alarms_all_sites,
    cron_job_poll_modbus_registers_all_sites,
    cron_job_prune_audit_events,
)
from scheduler.locks import lock_manager

logger = get_logger(__name__)


# Global scheduler instance
_scheduler: AsyncIOScheduler | None = None
# Background task retrying the start while Redis is unreachable (None when not waiting).
_start_retry_task: asyncio.Task | None = None


def scheduler_ready() -> bool:
    """
    Whether the scheduler is where it should be: running, or deliberately disabled
    (SCHEDULER_ENABLED=false). False while it waits for Redis or after it failed to start.
    """
    return not settings.scheduler_enabled or _scheduler is not None


async def start_scheduler() -> None:
    """
    Start the APScheduler, or, if Redis is unreachable, keep retrying in the background.
    """
    global _start_retry_task

    if not settings.scheduler_enabled:
        logger.info("Scheduler is disabled")
        return

    if await check_redis_health():
        await _start()
        return

    logger.warning("Redis unavailable, scheduler will start once it is reachable")
    _start_retry_task = asyncio.create_task(_start_when_redis_is_reachable())


async def _start_when_redis_is_reachable() -> None:
    """Retry the start with exponential backoff until Redis answers."""
    global _start_retry_task

    retry_delay_s = float(settings.scheduler_leader_retry_interval)
    while True:
        await asyncio.sleep(retry_delay_s)
        if await check_redis_health():
            logger.info("Redis reachable again, starting the scheduler")
            await _start()
            _start_retry_task = None
            return
        retry_delay_s = min(retry_delay_s * 2, SCHEDULER_START_RETRY_MAX_DELAY_SECONDS)
        logger.warning(
            f"Redis still unavailable, retrying the scheduler start in {retry_delay_s:.0f}s"
        )


async def _start() -> None:
    """Create and start the scheduler, join leader election and register the jobs."""
    global _scheduler

    try:
        # Initialize scheduler
        _scheduler = AsyncIOScheduler()

        # Start scheduler
        _scheduler.start()
        logger.info("APScheduler started")

        # Start leader election heartbeat
        await lock_manager.start_heartbeat()

        # Attempt initial leader acquisition
        await lock_manager.acquire_leader_lock()

        # Register scheduled jobs
        register_jobs()

    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}", exc_info=True)
        _scheduler = None


async def stop_scheduler() -> None:
    """
    Stop the APScheduler (or a pending start retry) and cleanup resources.
    """
    global _scheduler, _start_retry_task

    if _start_retry_task is not None:
        _start_retry_task.cancel()
        try:
            await _start_retry_task
        except asyncio.CancelledError:
            pass
        _start_retry_task = None

    if _scheduler is None:
        return
    try:
        # Stop heartbeat
        await lock_manager.stop_heartbeat()

        # Release leader lock
        await lock_manager.release_leader_lock()

        # Shutdown scheduler
        _scheduler.shutdown(wait=True)
        _scheduler = None
        logger.info("APScheduler stopped")

    except Exception as e:
        logger.error(f"Error stopping scheduler: {e}", exc_info=True)


def _wrap_job_with_locks(job_func: Callable, job_id: str) -> Callable:
    """
    Wrap a job function with leader and per-job lock checks.

    Returns a callable that APScheduler can invoke.

    Args:
        job_func: Original job function (async)
        job_id: Job identifier

    Returns:
        Async function that wraps the original with lock checks
    """

    async def wrapped_job():
        """Wrapped job with lock verification."""
        # Check if we're the leader
        if not await lock_manager.is_leader():
            logger.debug(f"Skipping job {job_id} - not the leader")
            return

        # Check Redis connectivity
        if not await check_redis_health():
            logger.warning(f"Skipping job {job_id} - Redis unavailable")
            return

        # Execute job (no per-job lock: only the leader gets here, and max_instances=1 keeps
        # a run from overlapping the previous one)
        try:
            logger.info(f"Executing scheduled job: {job_id} (pod: {lock_manager.pod_id})")
            await job_func()
        except Exception as e:
            logger.error(f"Error executing job {job_id}: {e}", exc_info=True)

    return wrapped_job


def add_job(
    job_func: Callable, trigger: Any, job_id: str, name: str | None = None, **kwargs
) -> None:
    """
    Add a job to the scheduler with automatic lock wrapping.

    Args:
        job_func: Async function to execute
        trigger: APScheduler trigger (e.g., IntervalTrigger, CronTrigger)
        job_id: Unique job identifier
        name: Human-readable job name (defaults to job_id)
        **kwargs: Additional job parameters
    """
    if _scheduler is None:
        logger.warning(f"Cannot add job {job_id}: scheduler not initialized")
        return

    # Wrap job function with lock checks
    wrapped_job = _wrap_job_with_locks(job_func, job_id)

    # One run of a job at a time (APScheduler's default, made explicit: it replaces the old
    # per-job Redis lock). A run still going at the next tick makes APScheduler skip that tick.
    kwargs.setdefault("max_instances", 1)

    _scheduler.add_job(
        wrapped_job,
        trigger=trigger,
        id=job_id,
        name=name or job_id,
        replace_existing=True,
        **kwargs,
    )
    logger.info(f"Registered scheduled job: {job_id} ({name or job_id})")


def register_jobs() -> None:
    """
    Register all scheduled jobs with the scheduler.

    This function should be called after the scheduler is started.
    Each job registration is handled by a separate function for clarity.
    """
    if _scheduler is None:
        logger.warning("Cannot register jobs: scheduler not initialized")
        return

    # Register all cron jobs
    _register_modbus_polling_job()
    _register_alarm_evaluation_job()
    _register_profile_point_job()
    register_report_jobs(add_job)
    _register_audit_events_prune_job()

    logger.info("All scheduled jobs registered")


def _register_modbus_polling_job() -> None:
    """
    Register the Modbus polling cron job.

    Polls Modbus registers at configured interval and stores data in Redis cache.
    """
    add_job(
        job_func=cron_job_poll_modbus_registers_all_sites,
        trigger=IntervalTrigger(seconds=settings.poll_interval_seconds),
        job_id="modbus_poll",
        name="Modbus Register Polling",
    )


def _register_alarm_evaluation_job() -> None:
    """
    Register the alarm evaluation job: every site's enabled alarms, from stored readings, every
    ALARM_EVALUATION_INTERVAL_SECONDS (its own interval, not the poll interval). It runs separately
    from polling and reads only the database.
    """
    add_job(
        job_func=cron_job_evaluate_alarms_all_sites,
        trigger=IntervalTrigger(seconds=settings.alarm_evaluation_interval_seconds),
        job_id="alarm_evaluation",
        name="Alarm Evaluation",
    )


def _register_profile_point_job() -> None:
    """
    Register the profile virtual point job: every site profile's declared virtual points, computed
    from stored readings and stored, every poll interval. It runs separately from polling (a slow
    or failing function never delays a poll) and catches up on windows it missed.
    """
    add_job(
        job_func=cron_job_compute_profile_points_all_sites,
        trigger=IntervalTrigger(seconds=settings.poll_interval_seconds),
        job_id="profile_point_compute",
        name="Profile Virtual Points",
    )


def _register_audit_events_prune_job() -> None:
    """
    Register the audit log retention job: deletes audit events older than
    AUDIT_EVENTS_RETENTION_DAYS every AUDIT_EVENTS_PRUNE_INTERVAL_HOURS, and once soon after the
    scheduler starts (a process restarted more often than daily still prunes).
    """
    add_job(
        job_func=cron_job_prune_audit_events,
        trigger=IntervalTrigger(hours=AUDIT_EVENTS_PRUNE_INTERVAL_HOURS),
        job_id=SCHEDULER_JOB_ID_AUDIT_EVENTS_PRUNE,
        name="Audit Events Retention",
        next_run_time=datetime.now(UTC),
    )
