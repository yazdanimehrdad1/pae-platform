"""The periodic background jobs: one asyncio task each, started in the app lifespan. A job runs at
startup, then every interval. A failed run is retried after RETRY_AFTER_FAILURE_S, not the whole
interval: at startup the other services may still be starting. An interval of 0 disables a job.

- the site profile sync (`site_profile_sync_job`): reads every site's catalog from backend-ot and
  stores it as pending changes (it never approves anything)
- the forecast refresh (`forecast_refresh_job`): the PV and the load forecast (any Refreshable;
  `name` tells them apart)
- the audit event prune (`audit_events_prune_job`): deletes auth events older than
  AUDIT_EVENTS_RETENTION_DAYS (30), daily

One uvicorn worker runs this service; with several replicas, give one of them the jobs only
(SITE_PROFILE_SYNC_INTERVAL_MINUTES=0, FORECAST_FETCH_INTERVAL_MINUTES=0 and
LOAD_FORECAST_REFRESH_INTERVAL_MINUTES=0 on the others)."""

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable

from intelli_gateway.constants.audit_events import AUDIT_EVENTS_PRUNE_INTERVAL_MINUTES
from intelli_gateway.interfaces.refreshable import Prunable, Refreshable, Syncable
from intelli_gateway.utils.exceptions import UpstreamUnavailableError

logger = logging.getLogger(__name__)

RETRY_AFTER_FAILURE_S = 30.0


class RefreshJob:
    """Runs `run_once` every interval. Logs `<event_prefix>_upstream_unavailable` (a warning) and
    `<event_prefix>_run_failed` (with the traceback); `log_fields` are added to both."""

    def __init__(
        self,
        run_once: Callable[[], Awaitable[object]],
        interval_minutes: int,
        *,
        task_name: str,
        event_prefix: str,
        log_fields: dict[str, str] | None = None,
        retry_after_failure_s: float = RETRY_AFTER_FAILURE_S,
    ) -> None:
        self._run_once = run_once
        self._interval_s = interval_minutes * 60
        self._retry_s = min(retry_after_failure_s, self._interval_s)
        self._task_name = task_name
        self._event_prefix = event_prefix
        self._log_fields = log_fields or {}
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        if self._interval_s <= 0 or self._task is not None:
            return
        self._task = asyncio.create_task(self._run(), name=self._task_name)

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def _run(self) -> None:
        while True:
            delay_s = self._interval_s
            try:
                await self._run_once()
            except asyncio.CancelledError:
                raise
            except UpstreamUnavailableError as error:  # e.g. backend-ot still starting
                logger.warning(
                    f"{self._event_prefix}_upstream_unavailable",
                    extra={
                        "fields": {
                            **self._log_fields,
                            "error": str(error),
                            "retry_in_s": self._retry_s,
                        }
                    },
                )
                delay_s = self._retry_s
            except Exception:  # never let one bad run end the job
                if self._log_fields:
                    logger.exception(
                        f"{self._event_prefix}_run_failed", extra={"fields": self._log_fields}
                    )
                else:
                    logger.exception(f"{self._event_prefix}_run_failed")
                delay_s = self._retry_s
            await asyncio.sleep(delay_s)


def site_profile_sync_job(
    service: Syncable,
    interval_minutes: int,
    retry_after_failure_s: float = RETRY_AFTER_FAILURE_S,
) -> RefreshJob:
    return RefreshJob(
        service.sync_all,
        interval_minutes,
        task_name="site-profile-sync",
        event_prefix="site_profile_sync",
        retry_after_failure_s=retry_after_failure_s,
    )


def forecast_refresh_job(
    service: Refreshable,
    interval_minutes: int,
    retry_after_failure_s: float = RETRY_AFTER_FAILURE_S,
    name: str = "forecast",
) -> RefreshJob:
    async def refresh_and_log() -> None:
        result = await service.refresh()
        failed = [site.site_id for site in result.sites if not site.ok]
        logger.info(
            "forecast_refresh_run",
            extra={"fields": {"job": name, "sites": len(result.sites), "failed_sites": failed}},
        )

    return RefreshJob(
        refresh_and_log,
        interval_minutes,
        task_name=f"{name}-refresh",
        event_prefix="forecast_refresh",
        log_fields={"job": name},
        retry_after_failure_s=retry_after_failure_s,
    )


def audit_events_prune_job(
    service: Prunable,
    interval_minutes: int = AUDIT_EVENTS_PRUNE_INTERVAL_MINUTES,
    retry_after_failure_s: float = RETRY_AFTER_FAILURE_S,
) -> RefreshJob:
    async def prune_and_log() -> None:
        pruned = await service.prune_events()
        logger.info("audit_events_pruned", extra={"fields": {"pruned": pruned}})

    return RefreshJob(
        prune_and_log,
        interval_minutes,
        task_name="audit-events-prune",
        event_prefix="audit_events_prune",
        retry_after_failure_s=retry_after_failure_s,
    )
