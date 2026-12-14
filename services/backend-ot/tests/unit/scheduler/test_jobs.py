"""Unit tests for the Modbus poll job (scheduler.jobs).

Invariant guarded: the cloud poller reads only sites in cloud mode; an edge site's readings come
from its edge collector, so the job never polls it. All cloud sites go to one poll cycle (one lane per
endpoint, across sites). The site list and the poll cycle are fakes.
"""

import pytest

import scheduler.jobs as jobs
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
