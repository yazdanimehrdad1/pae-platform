"""The box's four loops, independent of each other so a WAN outage never stops collection:

- collect: every EDGE_POLL_INTERVAL_SECONDS, read every device in the cached plan, queue the batches;
- plan:    every EDGE_PLAN_CHECK_SECONDS (and on every reconnect), compare the fingerprint, and fetch
           the plan when it differs or when it is older than EDGE_PLAN_REFRESH_SECONDS;
- upload:  send the oldest queued batches until the queue is empty, backing off while the cloud is out;
- status:  every EDGE_STATUS_SECONDS, report how each device was last read (also when none can be read,
           when there is nothing to upload). A report that fails is skipped: the next one replaces it.

A heartbeat file is touched after each collect round; the container's health check reads it.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from edge_collector.cloud import CloudClient, CloudRefusedError
from edge_collector.config import Settings
from edge_collector.device_health import DeviceHealth
from edge_collector.modbus_reader import RegisterReader
from edge_collector.plan_cache import load_plan, save_plan
from edge_collector.poll import poll_device
from edge_collector.queue import BatchQueue
from edge_collector.schemas.backend_ot import EdgePollPlan, EdgeReadingsUpload, EdgeStatusReport

logger = logging.getLogger(__name__)

PLAN_FILE = "poll-plan.json"
QUEUE_FILE = "queue.sqlite3"
HEARTBEAT_FILE = "heartbeat"
MAX_BACKOFF_SECONDS = 300.0


def heartbeat_path(data_dir: Path) -> Path:
    return data_dir / HEARTBEAT_FILE


@dataclass
class Collector:
    settings: Settings
    cloud: CloudClient
    reader: RegisterReader
    queue: BatchQueue
    plan: EdgePollPlan | None = None
    plan_fetched_at: float = 0.0
    cloud_reachable: bool = False
    health: DeviceHealth = field(default_factory=DeviceHealth)
    stopping: asyncio.Event = field(default_factory=asyncio.Event)

    @property
    def plan_path(self) -> Path:
        return self.settings.data_dir / PLAN_FILE

    # --- plan ---

    async def refresh_plan(self, force: bool = False) -> None:
        """Fetch the plan when the fingerprint differs (or force). Leaves the cached plan on any failure."""
        held = self.plan.fingerprint if self.plan is not None else None
        stale = time.monotonic() - self.plan_fetched_at > self.settings.plan_refresh_seconds
        if not force and held is not None and not stale:
            if await self.cloud.fingerprint(held) == held:
                return
        plan = await self.cloud.poll_plan()
        save_plan(self.plan_path, plan)
        if plan.fingerprint != held:
            points = sum(len(device.points) for device in plan.devices)
            logger.info("new poll plan %s: %s device(s), %s point(s)", plan.fingerprint, len(plan.devices), points)
        self.plan = plan
        self.plan_fetched_at = time.monotonic()

    async def plan_loop(self) -> None:
        while not self.stopping.is_set():
            try:
                await self.refresh_plan(force=not self.cloud_reachable)
                self.cloud_reachable = True
            except CloudRefusedError as error:
                self.cloud_reachable = False
                logger.error("cloud refused the box (%s); still collecting with the cached plan", error)
            except httpx.HTTPError as error:
                self.cloud_reachable = False
                logger.warning("cloud unreachable for the plan check: %s", error)
            await self._sleep(self.settings.plan_check_seconds)

    # --- collect ---

    async def collect_once(self) -> int:
        """Read every device in the plan and queue the batches; returns how many were queued."""
        plan = self.plan
        if plan is None:
            return 0
        polls = await asyncio.gather(*(poll_device(self.reader, device) for device in plan.devices))
        queued = 0
        for poll in polls:
            if poll.read is not None:
                self.health.record(poll.device_id, poll.checked_at, poll.read)
            if poll.batch is not None:
                self.queue.put(plan.fingerprint, poll.batch)
                queued += 1
        return queued

    async def collect_loop(self) -> None:
        while not self.stopping.is_set():
            started = time.monotonic()
            try:
                await self.collect_once()
            except Exception:  # noqa: BLE001 - a bug in one round must not stop collection
                logger.exception("collect round failed")
            heartbeat_path(self.settings.data_dir).touch()
            await self._sleep(max(0.0, self.settings.poll_interval_seconds - (time.monotonic() - started)))

    # --- upload ---

    async def upload_once(self) -> int:
        """Send the oldest queued batches; returns how many left the queue (0 = queue empty)."""
        queued = self.queue.oldest(self.settings.upload_batches)
        if not queued:
            return 0
        upload = EdgeReadingsUpload(
            fingerprint=queued[0].fingerprint,
            queue_depth=max(0, self.queue.depth() - len(queued)),
            batches=[item.batch for item in queued],
        )
        result = await self.cloud.upload(upload)
        self.queue.remove([item.queue_id for item in queued])
        if result.rejected_point_ids or result.rejected_batches:
            logger.warning(
                "cloud dropped %s batch(es) and point(s) %s (no longer in the plan)",
                result.rejected_batches, result.rejected_point_ids,
            )
        if self.plan is not None and result.fingerprint != self.plan.fingerprint:
            self.plan_fetched_at = 0.0  # the next plan check fetches the new plan
        return len(queued)

    async def upload_loop(self) -> None:
        backoff = 1.0
        while not self.stopping.is_set():
            try:
                sent = await self.upload_once()
                backoff = 1.0
                if sent == 0:
                    await self._sleep(self.settings.poll_interval_seconds)
                continue
            except CloudRefusedError as error:
                logger.error("cloud refused the upload (%s); readings stay queued", error)
            except (httpx.HTTPError, httpx.InvalidURL) as error:
                logger.warning("upload failed (%s); %s batch(es) queued", error, self.queue.depth())
            await self._sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)

    # --- status ---

    async def report_status_once(self) -> bool:
        """Report how each device of the plan was last read; False when there is no plan yet."""
        plan = self.plan
        if plan is None:
            return False
        report = EdgeStatusReport(
            fingerprint=plan.fingerprint, queue_depth=self.queue.depth(), devices=self.health.report(plan)
        )
        result = await self.cloud.report_status(report)
        if result.fingerprint != plan.fingerprint:
            self.plan_fetched_at = 0.0  # the next plan check fetches the new plan
        return True

    async def status_loop(self) -> None:
        while not self.stopping.is_set():
            await self._sleep(self.settings.status_seconds)
            try:
                await self.report_status_once()
            except CloudRefusedError as error:
                logger.error("cloud refused the status report (%s)", error)
            except (httpx.HTTPError, httpx.InvalidURL) as error:
                logger.warning("status report failed (%s); the next one replaces it", error)

    # --- lifecycle ---

    async def _sleep(self, seconds: float) -> None:
        try:
            await asyncio.wait_for(self.stopping.wait(), timeout=seconds)
        except TimeoutError:
            pass

    async def run(self) -> None:
        self.plan = load_plan(self.plan_path)
        if self.plan is None:
            logger.info("no cached poll plan: waiting for the cloud before collecting")
        else:
            logger.info("cached poll plan %s loaded", self.plan.fingerprint)
        await asyncio.gather(self.plan_loop(), self.collect_loop(), self.upload_loop(), self.status_loop())
