"""Cloud link database operations (the cloud_poll_links table): one row per cloud-mode site.

The callers check that the site exists first.
"""

from pydantic import TypeAdapter
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from db.connection import get_async_session_factory
from logger import get_logger
from schemas.api_models import CloudLinkResponse, CloudLinkType, CloudLinkUpsertRequest
from schemas.db_models.orm_models import CloudPollLinkRecord

logger = get_logger(__name__)

_LINK_TYPE: TypeAdapter[CloudLinkType] = TypeAdapter(CloudLinkType)


def _to_response(record: CloudPollLinkRecord) -> CloudLinkResponse:
    link_type: CloudLinkType = _LINK_TYPE.validate_python(record.link_type)
    return CloudLinkResponse(
        site_id=record.site_id,
        aggregator_host=record.aggregator_host,
        aggregator_port=record.aggregator_port,
        link_type=link_type,
        allow_list_risk_accepted=record.allow_list_risk_accepted,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


async def get_cloud_link(site_id: int) -> CloudLinkResponse | None:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        record = await session.scalar(select(CloudPollLinkRecord).where(CloudPollLinkRecord.site_id == site_id))
        return _to_response(record) if record is not None else None


async def upsert_cloud_link(site_id: int, link: CloudLinkUpsertRequest) -> CloudLinkResponse:
    """Create the site's link, or replace it."""
    values = {
        "aggregator_host": link.aggregator_host.strip(),
        "aggregator_port": link.aggregator_port,
        "link_type": link.link_type,
        "allow_list_risk_accepted": link.allow_list_risk_accepted,
    }
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        statement = (
            insert(CloudPollLinkRecord)
            .values(site_id=site_id, **values)
            .on_conflict_do_update(index_elements=[CloudPollLinkRecord.site_id], set_={**values, "updated_at": func.now()})
            .returning(CloudPollLinkRecord)
        )
        record = await session.scalar(statement)
        await session.commit()
        assert record is not None  # INSERT ... ON CONFLICT DO UPDATE ... RETURNING always returns the row
        logger.info(f"Saved cloud link for site {site_id} ({link.link_type})")
        return _to_response(record)


async def delete_cloud_link(site_id: int) -> CloudLinkResponse | None:
    """Delete the site's link and return it; None if it had none."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        deleted = await session.scalar(
            delete(CloudPollLinkRecord).where(CloudPollLinkRecord.site_id == site_id).returning(CloudPollLinkRecord)
        )
        if deleted is None:
            return None
        await session.commit()
        logger.info(f"Deleted cloud link for site {site_id}")
        return _to_response(deleted)
