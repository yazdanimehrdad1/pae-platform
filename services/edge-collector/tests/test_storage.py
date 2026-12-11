"""
The box's disk state: the queue of unsent batches, the cached plan, and the token.

Invariants guarded: batches come out oldest first, one fingerprint per upload, and survive reopening;
the queue never grows past its limit (oldest dropped); the plan is written atomically and a broken
file reads as no plan; the token file wins over EDGE_TOKEN, and an empty file means not paired.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from fakes import plan

from edge_collector.config import Settings
from edge_collector.plan_cache import load_plan, save_plan
from edge_collector.queue import BatchQueue
from edge_collector.schemas.backend_ot import EdgeDeviceBatch, EdgePointValue

T0 = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def batch(seconds: int) -> EdgeDeviceBatch:
    return EdgeDeviceBatch(
        device_id=1, timestamp=T0 + timedelta(seconds=seconds), readings=[EdgePointValue(device_point_id=11, value=1.0)]
    )


class TestQueue:
    def test_oldest_first_and_survives_reopening(self, tmp_path: Path) -> None:
        queue = BatchQueue(tmp_path / "q.sqlite3", max_batches=1000)
        for seconds in (0, 10, 20):
            queue.put("2@t1", batch(seconds))
        queue.close()
        reopened = BatchQueue(tmp_path / "q.sqlite3", max_batches=1000)
        assert [item.batch.timestamp for item in reopened.oldest(2)] == [T0, T0 + timedelta(seconds=10)]
        assert reopened.depth() == 3
        reopened.close()

    def test_one_fingerprint_per_upload(self, tmp_path: Path) -> None:
        queue = BatchQueue(tmp_path / "q.sqlite3", max_batches=1000)
        queue.put("2@t1", batch(0))
        queue.put("3@t2", batch(10))
        queue.put("2@t1", batch(20))
        assert [(item.fingerprint, item.batch.timestamp) for item in queue.oldest(10)] == [
            ("2@t1", T0), ("2@t1", T0 + timedelta(seconds=20)),
        ]
        queue.close()

    def test_remove_and_empty(self, tmp_path: Path) -> None:
        queue = BatchQueue(tmp_path / "q.sqlite3", max_batches=1000)
        queue.put("2@t1", batch(0))
        queue.remove([item.queue_id for item in queue.oldest(10)])
        assert queue.oldest(10) == []
        assert queue.depth() == 0
        queue.close()

    def test_full_queue_drops_the_oldest(self, tmp_path: Path) -> None:
        queue = BatchQueue(tmp_path / "q.sqlite3", max_batches=2)
        for seconds in (0, 10, 20):
            queue.put("2@t1", batch(seconds))
        assert [item.batch.timestamp for item in queue.oldest(10)] == [T0 + timedelta(seconds=10), T0 + timedelta(seconds=20)]
        queue.close()


class TestPlanCache:
    def test_round_trip(self, tmp_path: Path) -> None:
        save_plan(tmp_path / "plan.json", plan())
        assert load_plan(tmp_path / "plan.json") == plan()
        assert not (tmp_path / "plan.tmp").exists()

    def test_missing_or_broken_is_no_plan(self, tmp_path: Path) -> None:
        assert load_plan(tmp_path / "plan.json") is None
        (tmp_path / "plan.json").write_text("{not json", encoding="utf-8")
        assert load_plan(tmp_path / "plan.json") is None


class TestToken:
    def test_file_wins_over_env(self, tmp_path: Path) -> None:
        token_file = tmp_path / "token"
        token_file.write_text("from-file\n", encoding="utf-8")
        settings = Settings.model_validate({"EDGE_TOKEN": "from-env", "EDGE_TOKEN_FILE": str(token_file)})
        assert settings.read_token() == "from-file"

    def test_empty_or_missing_file_falls_back(self, tmp_path: Path) -> None:
        (tmp_path / "token").write_text("  ", encoding="utf-8")
        settings = Settings.model_validate({"EDGE_TOKEN_FILE": str(tmp_path / "token")})
        assert settings.read_token() is None
        settings = Settings.model_validate({"EDGE_TOKEN": "from-env", "EDGE_TOKEN_FILE": str(tmp_path / "absent")})
        assert settings.read_token() == "from-env"
