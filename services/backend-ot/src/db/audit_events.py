"""Audit log database operations (the audit_events table). Rows are inserted by the audit
middleware and deleted only by the audit_events_prune job once older than the retention."""

from datetime import datetime

from sqlalchemy import delete, select

from db.connection import get_async_session_factory
from helpers.audit.events import to_audit_event
from schemas.api_models.audit_events import AuditEvent, AuditEventCreate, AuditEventStored
from schemas.db_models.orm_models import AuditEventRecord


def _to_event(record: AuditEventRecord) -> AuditEvent:
    return to_audit_event(AuditEventStored.model_validate(record, from_attributes=True))


async def insert_audit_event(event: AuditEventCreate) -> None:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        session.add(AuditEventRecord(**event.model_dump()))
        await session.commit()


async def list_audit_events(
    *, limit: int, before: int | None, site_id: int | None, site_ids: frozenset[int] | None
) -> list[AuditEvent]:
    """Newest first, in the standard audit shape. `site_id` = that site's events; `site_ids`
    (not None) = only events of those sites (events of no site are left out)."""
    query = select(AuditEventRecord).order_by(AuditEventRecord.id.desc()).limit(limit)
    if before is not None:
        query = query.where(AuditEventRecord.id < before)
    if site_id is not None:
        query = query.where(AuditEventRecord.site_id == site_id)
    if site_ids is not None:
        query = query.where(AuditEventRecord.site_id.in_(sorted(site_ids)))
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        records = await session.scalars(query)
        return [_to_event(record) for record in records]


async def delete_audit_events_older_than(cutoff: datetime) -> int:
    """Deletes every event that occurred before `cutoff`; returns how many rows went."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        result = await session.execute(
            delete(AuditEventRecord).where(AuditEventRecord.occurred_at < cutoff)
        )
        await session.commit()
        return int(result.rowcount or 0)  # type: ignore[attr-defined]
