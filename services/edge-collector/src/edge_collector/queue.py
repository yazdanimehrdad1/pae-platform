"""The box's disk queue: every batch read waits here until backend-ot has stored it.

SQLite (Python's own sqlite3, WAL mode) in EDGE_DATA_DIR, so readings survive a WAN outage, a restart
or a power cut. Each batch keeps the plan fingerprint it was read with. When the queue is full, the
oldest batches are dropped (and logged): the box never fills its disk.
"""

import logging
import sqlite3
from pathlib import Path

from pydantic import BaseModel

from edge_collector.schemas.backend_ot import EdgeDeviceBatch

logger = logging.getLogger(__name__)


class QueuedBatch(BaseModel):
    queue_id: int
    fingerprint: str
    batch: EdgeDeviceBatch


class BatchQueue:
    def __init__(self, path: Path, max_batches: int) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._max_batches = max_batches
        self._connection = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.execute("PRAGMA synchronous=NORMAL")
        self._connection.execute(
            "CREATE TABLE IF NOT EXISTS batches ("
            " queue_id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " fingerprint TEXT NOT NULL,"
            " batch TEXT NOT NULL)"
        )

    def close(self) -> None:
        self._connection.close()

    def put(self, fingerprint: str, batch: EdgeDeviceBatch) -> None:
        self._connection.execute(
            "INSERT INTO batches (fingerprint, batch) VALUES (?, ?)", (fingerprint, batch.model_dump_json())
        )
        overflow = self.depth() - self._max_batches
        if overflow > 0:
            self._connection.execute(
                "DELETE FROM batches WHERE queue_id IN (SELECT queue_id FROM batches ORDER BY queue_id LIMIT ?)",
                (overflow,),
            )
            logger.warning("queue full (%s batches): dropped the %s oldest", self._max_batches, overflow)

    def oldest(self, limit: int) -> list[QueuedBatch]:
        """The oldest batches read with one fingerprint (an upload names one), at most limit of them."""
        first = self._connection.execute("SELECT fingerprint FROM batches ORDER BY queue_id LIMIT 1").fetchone()
        if first is None:
            return []
        rows = self._connection.execute(
            "SELECT queue_id, fingerprint, batch FROM batches WHERE fingerprint = ? ORDER BY queue_id LIMIT ?",
            (first[0], limit),
        ).fetchall()
        return [
            QueuedBatch(queue_id=row[0], fingerprint=row[1], batch=EdgeDeviceBatch.model_validate_json(row[2]))
            for row in rows
        ]

    def remove(self, queue_ids: list[int]) -> None:
        self._connection.executemany("DELETE FROM batches WHERE queue_id = ?", [(queue_id,) for queue_id in queue_ids])

    def depth(self) -> int:
        row = self._connection.execute("SELECT count(*) FROM batches").fetchone()
        return int(row[0])
