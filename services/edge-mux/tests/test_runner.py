"""
The box's loops against a fake cloud (httpx.MockTransport) and a fake reader.

Invariants guarded: no plan, no collecting; a plan is fetched only when its fingerprint changed (or
forced); a batch is removed from the queue only after backend-ot answered; a WAN failure or a refusal
(401/409) keeps everything queued; the box sends its version and token; an upload answer with a new
fingerprint makes the next check fetch the plan; the status report names each device of the plan as
it was last read, the queue depth and the held fingerprint, also when nothing could be read.
"""

import asyncio
import json
from pathlib import Path

import httpx
import pytest
from fakes import FakeReader, plan

from edge_mux import VERSION
from edge_mux.cloud import CloudClient, CloudRefusedError
from edge_mux.config import Settings
from edge_mux.queue import BatchQueue
from edge_mux.runner import Mux
from edge_mux.schemas.backend_ot import EdgeStatusReport


class FakeCloud:
    def __init__(self, fingerprint: str = "2@t1") -> None:
        self.fingerprint = fingerprint
        self.requests: list[httpx.Request] = []
        self.fail_with: int | Exception | None = None
        self.status_reports: list[dict[str, object]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.fail_with, Exception):
            raise self.fail_with
        if self.fail_with is not None:
            return httpx.Response(self.fail_with, json={"detail": "refused"})
        if request.url.path == "/api/edge/poll-plan":
            return httpx.Response(200, content=plan(self.fingerprint).model_dump_json())
        if request.url.path == "/api/edge/poll-plan/fingerprint":
            return httpx.Response(200, json={"fingerprint": self.fingerprint})
        body = json.loads(request.content)
        if request.url.path == "/api/edge/status":
            self.status_reports.append(body)
            return httpx.Response(200, json={"rejected_device_ids": [], "fingerprint": self.fingerprint})
        stored = sum(len(batch["readings"]) for batch in body["batches"])
        return httpx.Response(
            200, json={"stored": stored, "rejected_point_ids": [], "rejected_batches": 0, "fingerprint": self.fingerprint}
        )

    def paths(self) -> list[str]:
        return [request.url.path for request in self.requests]


@pytest.fixture
def cloud() -> FakeCloud:
    return FakeCloud()


@pytest.fixture
def mux(tmp_path: Path, cloud: FakeCloud) -> Mux:
    settings = Settings.model_validate({"EDGE_DATA_DIR": str(tmp_path), "EDGE_UPLOAD_BATCHES": 2})
    client = CloudClient("http://cloud.test", "pae_edge_token", 5.0, transport=httpx.MockTransport(cloud.handle))
    reader = FakeReader({("holding", 0): 5, ("holding", 1): 6})
    return Mux(settings=settings, cloud=client, reader=reader, queue=BatchQueue(tmp_path / "q.sqlite3", 1000))


class TestPlan:
    def test_no_plan_no_collecting(self, mux: Mux) -> None:
        assert asyncio.run(mux.collect_once()) == 0

    def test_first_fetch_then_only_the_fingerprint(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.refresh_plan())
        assert cloud.paths() == ["/api/edge/poll-plan", "/api/edge/poll-plan/fingerprint"]
        assert (mux.settings.data_dir / "poll-plan.json").is_file()

    def test_changed_fingerprint_fetches_the_plan(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        cloud.fingerprint = "3@t2"
        asyncio.run(mux.refresh_plan())
        assert mux.plan is not None and mux.plan.fingerprint == "3@t2"
        assert cloud.paths()[-1] == "/api/edge/poll-plan"

    def test_box_sends_token_version_and_held_fingerprint(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.refresh_plan())
        check = cloud.requests[-1]
        assert check.headers["Authorization"] == "Bearer pae_edge_token"
        assert check.headers["X-Edge-Mux-Version"] == VERSION
        assert check.headers["X-Edge-Plan-Fingerprint"] == "2@t1"

    def test_refusal_is_raised(self, mux: Mux, cloud: FakeCloud) -> None:
        cloud.fail_with = 401
        with pytest.raises(CloudRefusedError):
            asyncio.run(mux.refresh_plan())


class TestCollectAndUpload:
    def test_collect_then_upload_empties_the_queue(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        assert asyncio.run(mux.collect_once()) == 1
        assert asyncio.run(mux.upload_once()) == 1
        assert mux.queue.depth() == 0
        upload = json.loads(cloud.requests[-1].content)
        assert upload["fingerprint"] == "2@t1"
        assert upload["queue_depth"] == 0
        assert [reading["value"] for reading in upload["batches"][0]["readings"]] == [5.0, 6.0]

    def test_upload_sends_at_most_the_limit(self, mux: Mux) -> None:
        asyncio.run(mux.refresh_plan())
        for _ in range(3):
            asyncio.run(mux.collect_once())
        assert asyncio.run(mux.upload_once()) == 2
        assert mux.queue.depth() == 1

    def test_wan_failure_keeps_the_batches(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.collect_once())
        cloud.fail_with = httpx.ConnectError("no route")
        with pytest.raises(httpx.HTTPError):
            asyncio.run(mux.upload_once())
        assert mux.queue.depth() == 1

    def test_refused_upload_keeps_the_batches(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.collect_once())
        cloud.fail_with = 409
        with pytest.raises(CloudRefusedError):
            asyncio.run(mux.upload_once())
        assert mux.queue.depth() == 1

    def test_new_fingerprint_in_the_answer_forces_a_plan_fetch(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.collect_once())
        cloud.fingerprint = "3@t2"
        asyncio.run(mux.upload_once())
        assert mux.plan_fetched_at == 0.0

    def test_empty_queue_sends_nothing(self, mux: Mux, cloud: FakeCloud) -> None:
        assert asyncio.run(mux.upload_once()) == 0
        assert cloud.requests == []


class TestStatusReport:
    def test_no_plan_reports_nothing(self, mux: Mux, cloud: FakeCloud) -> None:
        assert asyncio.run(mux.report_status_once()) is False
        assert cloud.requests == []

    def test_reports_each_device_as_last_read(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.collect_once())
        assert asyncio.run(mux.report_status_once()) is True
        report = EdgeStatusReport.model_validate(cloud.status_reports[-1])
        assert (report.fingerprint, report.queue_depth) == ("2@t1", 1)
        assert [(status.device_id, status.state, status.error) for status in report.devices] == [(1, "ok", None)]
        assert report.devices[0].last_ok_at == report.devices[0].checked_at

    def test_a_device_that_stops_answering_is_failing_and_keeps_its_last_ok(
        self, mux: Mux, cloud: FakeCloud
    ) -> None:
        asyncio.run(mux.refresh_plan())
        asyncio.run(mux.collect_once())
        assert isinstance(mux.reader, FakeReader)
        mux.reader.failing = {0}
        asyncio.run(mux.collect_once())
        asyncio.run(mux.report_status_once())
        status = EdgeStatusReport.model_validate(cloud.status_reports[-1]).devices[0]
        assert (status.state, status.error) == ("failing", "holding 0+10: device not answering")
        assert status.last_ok_at is not None and status.last_ok_at < status.checked_at
        assert mux.queue.depth() == 1  # nothing new queued, yet the report says why

    def test_new_fingerprint_in_the_answer_forces_a_plan_fetch(self, mux: Mux, cloud: FakeCloud) -> None:
        asyncio.run(mux.refresh_plan())
        cloud.fingerprint = "3@t2"
        asyncio.run(mux.report_status_once())
        assert mux.plan_fetched_at == 0.0
