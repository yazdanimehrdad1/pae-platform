"""Integration tests for db/audit_events.py retention: delete_audit_events_older_than removes the
events that occurred before the cutoff, keeps the rest, and says how many went.
"""

from datetime import UTC, datetime, timedelta

from db.audit_events import delete_audit_events_older_than

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)


async def insert_event(db, occurred_at: datetime, route: str) -> None:
    await db.execute(
        "INSERT INTO audit_events (occurred_at, subject, roles, method, route, status_code)"
        " VALUES ($1, 'user-1', ARRAY['super_admin'], 'POST', $2, 201)",
        occurred_at,
        route,
    )


class TestDeleteOlderThan:
    async def test_old_events_go_recent_ones_stay(self, db):
        await insert_event(db, NOW - timedelta(days=45), "/api/old")
        await insert_event(db, NOW - timedelta(days=30, seconds=1), "/api/just-too-old")
        await insert_event(db, NOW - timedelta(days=29), "/api/recent")
        await insert_event(db, NOW, "/api/now")

        deleted = await delete_audit_events_older_than(NOW - timedelta(days=30))

        assert deleted == 2
        rows = await db.fetch("SELECT route FROM audit_events ORDER BY id")
        assert [row["route"] for row in rows] == ["/api/recent", "/api/now"]

    async def test_nothing_to_delete(self, db):
        await insert_event(db, NOW, "/api/now")

        assert await delete_audit_events_older_than(NOW - timedelta(days=30)) == 0
        assert await db.fetchval("SELECT count(*) FROM audit_events") == 1
