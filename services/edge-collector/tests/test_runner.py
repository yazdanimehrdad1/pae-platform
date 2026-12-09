"""
The box's loops against a fake cloud (httpx.MockTransport) and a fake reader.

Invariants guarded: no plan, no collecting; a plan is fetched only when its fingerprint changed (or
forced); a batch is removed from the queue only after backend-ot answered; a WAN failure or a refusal
(401/409) keeps everything queued; the box sends its version and token; an upload answer with a new
fingerprint makes the next check fetch the plan.
"""

import asyncio
import json
from pathlib import Path

import httpx
import pytest
from fakes import FakeReader, plan

from edge_collector import VERSION
from edge_collector.cloud import CloudClient, CloudRefusedError
from edge_collector.config import Settings
from edge_collector.queue import BatchQueue
from edge_collector.runner import Collector


class FakeCloud:
    def __init__(self, fingerprint: str = "2@t1") -> None:
        self.fingerprint = fingerprint
        self.requests: list[httpx.Request] = []
        self.fail_with: int | Exception | None = None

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
def collector(tmp_path: Path, cloud: FakeCloud) -> Collector:
    settings = Settings.model_validate({"EDGE_DATA_DIR": str(tmp_path), "EDGE_UPLOAD_BATCHES": 2})
    client = CloudClient("http://cloud.test", "pae_edge_token", 5.0, transport=httpx.MockTransport(cloud.handle))
    reader = FakeReader({("holding", 0): 5, ("holding", 1): 6})
    return Collector(settings=settings, cloud=client, reader=reader, queue=BatchQueue(tmp_path / "q.sqlite3", 1000))


class TestPlan:
    def test_no_plan_no_collecting(self, collector: Collector) -> None:
        assert asyncio.run(collector.collect_once()) == 0

    def test_first_fetch_then_only_the_fingerprint(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        asyncio.run(collector.refresh_plan())
        assert cloud.paths() == ["/api/edge/poll-plan", "/api/edge/poll-plan/fingerprint"]
        assert (collector.settings.data_dir / "poll-plan.json").is_file()

    def test_changed_fingerprint_fetches_the_plan(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        cloud.fingerprint = "3@t2"
        asyncio.run(collector.refresh_plan())
        assert collector.plan is not None and collector.plan.fingerprint == "3@t2"
        assert cloud.paths()[-1] == "/api/edge/poll-plan"

    def test_box_sends_token_version_and_held_fingerprint(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        asyncio.run(collector.refresh_plan())
        check = cloud.requests[-1]
        assert check.headers["Authorization"] == "Bearer pae_edge_token"
        assert check.headers["X-Edge-Collector-Version"] == VERSION
        assert check.headers["X-Edge-Plan-Fingerprint"] == "2@t1"

    def test_refusal_is_raised(self, collector: Collector, cloud: FakeCloud) -> None:
        cloud.fail_with = 401
        with pytest.raises(CloudRefusedError):
            asyncio.run(collector.refresh_plan())


class TestCollectAndUpload:
    def test_collect_then_upload_empties_the_queue(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        assert asyncio.run(collector.collect_once()) == 1
        assert asyncio.run(collector.upload_once()) == 1
        assert collector.queue.depth() == 0
        upload = json.loads(cloud.requests[-1].content)
        assert upload["fingerprint"] == "2@t1"
        assert upload["queue_depth"] == 0
        assert [reading["value"] for reading in upload["batches"][0]["readings"]] == [5.0, 6.0]

    def test_upload_sends_at_most_the_limit(self, collector: Collector) -> None:
        asyncio.run(collector.refresh_plan())
        for _ in range(3):
            asyncio.run(collector.collect_once())
        assert asyncio.run(collector.upload_once()) == 2
        assert collector.queue.depth() == 1

    def test_wan_failure_keeps_the_batches(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        asyncio.run(collector.collect_once())
        cloud.fail_with = httpx.ConnectError("no route")
        with pytest.raises(httpx.HTTPError):
            asyncio.run(collector.upload_once())
        assert collector.queue.depth() == 1

    def test_refused_upload_keeps_the_batches(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        asyncio.run(collector.collect_once())
        cloud.fail_with = 409
        with pytest.raises(CloudRefusedError):
            asyncio.run(collector.upload_once())
        assert collector.queue.depth() == 1

    def test_new_fingerprint_in_the_answer_forces_a_plan_fetch(self, collector: Collector, cloud: FakeCloud) -> None:
        asyncio.run(collector.refresh_plan())
        asyncio.run(collector.collect_once())
        cloud.fingerprint = "3@t2"
        asyncio.run(collector.upload_once())
        assert collector.plan_fetched_at == 0.0

    def test_empty_queue_sends_nothing(self, collector: Collector, cloud: FakeCloud) -> None:
        assert asyncio.run(collector.upload_once()) == 0
        assert cloud.requests == []
