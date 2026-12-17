"""Edge mux database operations (the edge_muxes table, one row per edge-mode site), and the
inputs of the poll plan fingerprint.

The callers check that the site exists first. Only a settings change (pairing, name, aggregator, token)
moves updated_at, which is part of the fingerprint; what the box reports (record_contact) doesn't.
"""

from datetime import datetime, timedelta

from sqlalchemy import delete, func, or_, select, update

from constants.edge import EDGE_LAST_USED_MIN_INTERVAL_SECONDS
from db.connection import get_async_session_factory
from logger import get_logger
from schemas.db_models.orm_models import (
    Device,
    DevicePoint,
    EdgeDeviceStatusRecord,
    EdgeMuxRecord,
)
from schemas.edge import EdgeDeviceHealth, EdgeDeviceStatus, EdgeMuxSettings
from schemas.edge.internal import EdgeMux, FingerprintInputs, NewToken

logger = get_logger(__name__)


def _to_model(record: EdgeMuxRecord) -> EdgeMux:
    return EdgeMux.model_validate(record, from_attributes=True)


def _settings_values(settings: EdgeMuxSettings) -> dict[str, str | int | None]:
    host = settings.aggregator_host.strip() if settings.aggregator_host is not None else None
    return {"name": settings.name.strip(), "aggregator_host": host, "aggregator_port": settings.aggregator_port}


async def get_edge_mux(site_id: int) -> EdgeMux | None:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        record = await session.scalar(select(EdgeMuxRecord).where(EdgeMuxRecord.site_id == site_id))
        return _to_model(record) if record is not None else None


async def list_edge_muxes() -> list[EdgeMux]:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        records = await session.scalars(select(EdgeMuxRecord).order_by(EdgeMuxRecord.site_id))
        return [_to_model(record) for record in records]


async def find_edge_mux_by_token_hash(token_hash: str) -> EdgeMux | None:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        record = await session.scalar(
            select(EdgeMuxRecord).where(EdgeMuxRecord.token_hash == token_hash)
        )
        return _to_model(record) if record is not None else None


async def create_edge_mux(site_id: int, settings: EdgeMuxSettings, token: NewToken) -> EdgeMux:
    """Pair a box with the site (the caller checked it has none)."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        record = EdgeMuxRecord(
            site_id=site_id,
            token_hash=token.token_hash,
            token_prefix=token.token_prefix,
            **_settings_values(settings),
        )
        session.add(record)
        await session.commit()
        await session.refresh(record)
        logger.info(f"Paired edge mux '{record.name}' with site {site_id}")
        return _to_model(record)


async def update_edge_mux_settings(site_id: int, settings: EdgeMuxSettings) -> EdgeMux | None:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        record = await session.scalar(
            update(EdgeMuxRecord)
            .where(EdgeMuxRecord.site_id == site_id)
            .values(**_settings_values(settings), updated_at=func.clock_timestamp())
            .returning(EdgeMuxRecord)
        )
        await session.commit()
        return _to_model(record) if record is not None else None


async def replace_edge_mux_token(site_id: int, token: NewToken) -> EdgeMux | None:
    """Give the pairing a new token; the old one stops working at once."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        record = await session.scalar(
            update(EdgeMuxRecord)
            .where(EdgeMuxRecord.site_id == site_id)
            .values(token_hash=token.token_hash, token_prefix=token.token_prefix, updated_at=func.clock_timestamp())
            .returning(EdgeMuxRecord)
        )
        await session.commit()
        if record is not None:
            logger.info(f"Replaced the edge mux token of site {site_id}")
        return _to_model(record) if record is not None else None


async def delete_edge_mux(site_id: int) -> EdgeMux | None:
    """Unpair the site's box (its token stops working); None if it had none."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        deleted = await session.scalar(
            delete(EdgeMuxRecord).where(EdgeMuxRecord.site_id == site_id).returning(EdgeMuxRecord)
        )
        if deleted is None:
            return None
        await session.commit()
        logger.info(f"Unpaired the edge mux of site {site_id}")
        return _to_model(deleted)


async def record_contact(
    site_id: int,
    seen_at: datetime,
    software_version: str | None,
    fingerprint: str | None,
    queue_depth: int | None = None,
    reading_at: datetime | None = None,
) -> None:
    """Note what the box just reported. A value it didn't send keeps the stored one."""
    values: dict[str, object] = {"last_seen_at": seen_at}
    if software_version is not None:
        values["software_version"] = software_version
    if fingerprint is not None:
        values["last_fingerprint"] = fingerprint
    if queue_depth is not None:
        values["queue_depth"] = queue_depth
    if reading_at is not None:
        values["last_reading_at"] = func.greatest(
            func.coalesce(EdgeMuxRecord.last_reading_at, reading_at), reading_at
        )
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        await session.execute(update(EdgeMuxRecord).where(EdgeMuxRecord.site_id == site_id).values(values))
        await session.commit()


async def replace_device_status(site_id: int, statuses: list[EdgeDeviceStatus], reported_at: datetime) -> None:
    """Replace the site's device status with the box's latest report (one transaction)."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        await session.execute(delete(EdgeDeviceStatusRecord).where(EdgeDeviceStatusRecord.site_id == site_id))
        session.add_all(
            EdgeDeviceStatusRecord(site_id=site_id, reported_at=reported_at, **status.model_dump())
            for status in statuses
        )
        await session.commit()


async def list_device_health(site_id: int) -> list[EdgeDeviceHealth]:
    """The site's device status as last reported, with device names, by name."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        rows = await session.execute(
            select(EdgeDeviceStatusRecord, Device.name)
            .join(Device, Device.device_id == EdgeDeviceStatusRecord.device_id)
            .where(EdgeDeviceStatusRecord.site_id == site_id)
            .order_by(Device.name)
        )
        return [
            EdgeDeviceHealth(
                device_id=record.device_id,
                device_name=device_name,
                state=record.state,
                checked_at=record.checked_at,
                last_ok_at=record.last_ok_at,
                error=record.error,
                reported_at=record.reported_at,
            )
            for record, device_name in rows.tuples()
        ]


async def get_fingerprint_inputs(site_id: int) -> FingerprintInputs:
    """Count and newest change of the site's NATIVE points (not deleted) on poll-enabled devices (not deleted)."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        row = (
            await session.execute(
                select(
                    func.count(DevicePoint.id),
                    func.greatest(func.max(DevicePoint.updated_at), func.max(Device.updated_at)),
                )
                .join(Device, Device.device_id == DevicePoint.device_id)
                .where(
                    Device.site_id == site_id,
                    Device.deleted_at.is_(None),
                    Device.poll_enabled.is_(True),
                    DevicePoint.deleted_at.is_(None),
                    DevicePoint.category == "NATIVE",
                )
            )
        ).one()
        return FingerprintInputs(point_count=row[0], latest_update=row[1])


async def record_token_use(site_id: int, client_ip: str | None) -> None:
    """Note that the box's token was just accepted, from this address. Written at most once per
    EDGE_LAST_USED_MIN_INTERVAL_SECONDS per box (a box calls every few seconds); doesn't move
    updated_at, so the fingerprint stays."""
    now = func.clock_timestamp()
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        await session.execute(
            update(EdgeMuxRecord)
            .where(
                EdgeMuxRecord.site_id == site_id,
                or_(
                    EdgeMuxRecord.last_used_at.is_(None),
                    EdgeMuxRecord.last_used_at
                    < now - timedelta(seconds=EDGE_LAST_USED_MIN_INTERVAL_SECONDS),
                ),
            )
            .values(last_used_at=now, last_used_ip=client_ip)
        )
        await session.commit()
