"""Unit tests for the scheduler jobs (scheduler.jobs): the Modbus poll and the audit log retention.

Invariant guarded: the cloud poller reads only sites in cloud mode; an edge site's readings come
from its edge mux, so the job never polls it. All cloud sites go to one poll cycle (one lane per
endpoint, across sites). The site list and the poll cycle are fakes.
The audit prune job deletes events older than AUDIT_EVENTS_RETENTION_DAYS before now and never
raises (the delete and the clock are fakes).
"""

from datetime import UTC, datetime, timedelta

import pytest

import scheduler.jobs as jobs
from constants.audit import AUDIT_EVENTS_RETENTION_DAYS
from schemas.api_models import AcquisitionMode, SiteResponse
from unit.site_fixtures import make_site


def site(site_id: int, mode: AcquisitionMode) -> SiteResponse:
    return make_site(profile=None).model_copy(update={"site_id": site_id, "acquisition_mode": mode})


def install(monkeypatch: pytest.MonkeyPatch, sites: list[SiteResponse]) -> list[int]:
    polled: list[int] = []

    async def fake_sites() -> list[SiteResponse]:
        return sites

    async def fake_poll(cycle_sites: list[SiteResponse]) -> None:
        polled.extend(site.site_id for site in cycle_sites)

    monkeypatch.setattr(jobs, "get_all_sites", fake_sites)
    monkeypatch.setattr(jobs, "poll_cloud_sites", fake_poll)
    return polled


class TestPollJob:
    async def test_polls_only_cloud_sites(self, monkeypatch: pytest.MonkeyPatch):
        polled = install(monkeypatch, [site(1, "cloud"), site(2, "edge"), site(3, "cloud")])

        await jobs.cron_job_poll_modbus_registers_all_sites()

        assert polled == [1, 3]

    async def test_only_edge_sites_means_no_polling(self, monkeypatch: pytest.MonkeyPatch):
        polled = install(monkeypatch, [site(2, "edge")])

        await jobs.cron_job_poll_modbus_registers_all_sites()

        assert polled == []


FIXED_NOW = datetime(2026, 12, 15, 3, 0, tzinfo=UTC)


class FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):  # type: ignore[no-untyped-def, override]
        return FIXED_NOW


class TestAuditPruneJob:
    async def test_deletes_events_older_than_the_retention(self, monkeypatch: pytest.MonkeyPatch):
        cutoffs: list[datetime] = []

        async def fake_delete(cutoff: datetime) -> int:
            cutoffs.append(cutoff)
            return 3

        monkeypatch.setattr(jobs, "datetime", FixedClock)
        monkeypatch.setattr(jobs, "delete_audit_events_older_than", fake_delete)

        await jobs.cron_job_prune_audit_events()

        assert AUDIT_EVENTS_RETENTION_DAYS == 30
        assert cutoffs == [FIXED_NOW - timedelta(days=30)]

    async def test_a_failing_delete_does_not_raise(self, monkeypatch: pytest.MonkeyPatch):
        async def failing_delete(cutoff: datetime) -> int:
            raise RuntimeError("database down")

        monkeypatch.setattr(jobs, "datetime", FixedClock)
        monkeypatch.setattr(jobs, "delete_audit_events_older_than", failing_delete)

        await jobs.cron_job_prune_audit_events()
