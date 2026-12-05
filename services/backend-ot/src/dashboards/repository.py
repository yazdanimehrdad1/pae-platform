"""The site_dashboards table: a site's dashboards, in their order (position)."""

from sqlalchemy import func as sql_func
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from db.connection import get_async_session_factory
from schemas.dashboards.api import (
    SiteDashboardCreateRequest,
    SiteDashboardResponse,
    SiteDashboardUpdateRequest,
)
from schemas.db_models.orm_models import SiteDashboard
from utils.exceptions import ConflictError, InternalError, NotFoundError, ValidationError

_NAME_INDEX = "uq_site_dashboards_site_name"


def _response(dashboard: SiteDashboard) -> SiteDashboardResponse:
    if dashboard.definition is None:
        raise InternalError(f"The stored definition of dashboard {dashboard.id} is invalid")
    return SiteDashboardResponse.model_validate(dashboard)


def _name_conflict(error: IntegrityError, name: str) -> ConflictError | None:
    if _NAME_INDEX in str(error):
        return ConflictError(f"A dashboard named '{name}' already exists on this site")
    return None


def _not_found(site_id: int, dashboard_id: int) -> NotFoundError:
    return NotFoundError(f"Dashboard {dashboard_id} not found on site {site_id}")


async def list_dashboards(site_id: int) -> list[SiteDashboardResponse]:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        result = await session.execute(
            select(SiteDashboard)
            .where(SiteDashboard.site_id == site_id)
            .order_by(SiteDashboard.position, SiteDashboard.id)
        )
        return [_response(dashboard) for dashboard in result.scalars().all()]


async def get_dashboard(site_id: int, dashboard_id: int) -> SiteDashboardResponse:
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        dashboard = await session.scalar(
            select(SiteDashboard).where(
                SiteDashboard.site_id == site_id, SiteDashboard.id == dashboard_id
            )
        )
        if dashboard is None:
            raise _not_found(site_id, dashboard_id)
        return _response(dashboard)


async def create_dashboard(
    site_id: int, request: SiteDashboardCreateRequest
) -> SiteDashboardResponse:
    """Insert it after the site's other dashboards. A site's first dashboard gets rank 1."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        last_position = await session.scalar(
            select(sql_func.max(SiteDashboard.position)).where(SiteDashboard.site_id == site_id)
        )
        dashboard = SiteDashboard(
            site_id=site_id,
            name=request.name,
            description=request.description,
            position=0 if last_position is None else last_position + 1,
            rank=1 if last_position is None else None,
            definition=request.definition,
        )
        session.add(dashboard)
        try:
            await session.commit()
        except IntegrityError as error:
            await session.rollback()
            conflict = _name_conflict(error, request.name)
            if conflict is not None:
                raise conflict from error
            raise
        await session.refresh(dashboard)
        return _response(dashboard)


async def update_dashboard(
    site_id: int, dashboard_id: int, request: SiteDashboardUpdateRequest
) -> SiteDashboardResponse:
    """Omitted fields keep their value. Refused (409) unless request.version is the stored one;
    every save bumps the version. The row is locked while it is checked and written, so two saves
    made on the same version can't both succeed."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        dashboard = await session.scalar(
            select(SiteDashboard)
            .where(SiteDashboard.site_id == site_id, SiteDashboard.id == dashboard_id)
            .with_for_update()
        )
        if dashboard is None:
            raise _not_found(site_id, dashboard_id)
        if dashboard.version != request.version:
            raise ConflictError(
                f"Dashboard {dashboard_id} was saved by someone else (version {dashboard.version}, "
                f"this edit was made on version {request.version}): reload it and make the change again",
                payload={"current_version": dashboard.version},
            )
        if request.name is not None:
            dashboard.name = request.name
        if request.description is not None:
            dashboard.description = request.description
        if request.definition is not None:
            dashboard.definition = request.definition
        dashboard.version += 1
        try:
            await session.commit()
        except IntegrityError as error:
            await session.rollback()
            conflict = _name_conflict(error, request.name or dashboard.name)
            if conflict is not None:
                raise conflict from error
            raise
        await session.refresh(dashboard)
        return _response(dashboard)


async def delete_dashboard(site_id: int, dashboard_id: int) -> SiteDashboardResponse:
    """Ranked dashboards after a deleted ranked one move up, so ranks stay 1, 2, ... without gaps."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        dashboard = await session.scalar(
            select(SiteDashboard)
            .where(SiteDashboard.site_id == site_id, SiteDashboard.id == dashboard_id)
            .with_for_update()
        )
        if dashboard is None:
            raise _not_found(site_id, dashboard_id)
        deleted = _response(dashboard)
        deleted_rank = dashboard.rank
        await session.delete(dashboard)
        if deleted_rank is not None:
            await session.flush()
            result = await session.execute(
                select(SiteDashboard)
                .where(SiteDashboard.site_id == site_id, SiteDashboard.rank > deleted_rank)
                .order_by(SiteDashboard.rank)
                .with_for_update()
            )
            # In rank order, one at a time: each moves into the rank just freed.
            for later in result.scalars().all():
                if later.rank is not None:
                    later.rank -= 1
                    await session.flush()
        await session.commit()
        return deleted


async def reorder_dashboards(site_id: int, dashboard_ids: list[int]) -> list[SiteDashboardResponse]:
    """Set the order: `dashboard_ids` must name every dashboard of the site exactly once."""
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        result = await session.execute(
            select(SiteDashboard).where(SiteDashboard.site_id == site_id).with_for_update()
        )
        dashboards = {dashboard.id: dashboard for dashboard in result.scalars().all()}
        if len(set(dashboard_ids)) != len(dashboard_ids) or set(dashboard_ids) != set(dashboards):
            raise ValidationError(
                f"dashboard_ids must list each of the site's dashboards once: {sorted(dashboards)}"
            )
        for position, dashboard_id in enumerate(dashboard_ids):
            dashboards[dashboard_id].position = position
        await session.commit()
        ordered = [dashboards[dashboard_id] for dashboard_id in dashboard_ids]
        for dashboard in ordered:
            await session.refresh(dashboard)
        return [_response(dashboard) for dashboard in ordered]


async def rank_dashboards(site_id: int, ranked_ids: list[int]) -> list[SiteDashboardResponse]:
    """Give `ranked_ids` ranks 1, 2, ... in that order; every other dashboard of the site loses its
    rank. Doesn't change any dashboard's version: the ranking is the site's choice, not a
    dashboard edit. Returns the site's dashboards in tab order."""
    if len(set(ranked_ids)) != len(ranked_ids):
        raise ValidationError(f"dashboard_ids must name each dashboard once: {ranked_ids}")
    session_factory = get_async_session_factory()
    async with session_factory() as session:
        result = await session.execute(
            select(SiteDashboard)
            .where(SiteDashboard.site_id == site_id)
            .order_by(SiteDashboard.position, SiteDashboard.id)
            .with_for_update()
        )
        dashboards = list(result.scalars().all())
        site_ids = {dashboard.id for dashboard in dashboards}
        for dashboard_id in ranked_ids:
            if dashboard_id not in site_ids:
                raise _not_found(site_id, dashboard_id)
        # Clear first, then set: the partial unique index allows each rank once per site.
        for dashboard in dashboards:
            dashboard.rank = None
        await session.flush()
        new_ranks = {dashboard_id: index + 1 for index, dashboard_id in enumerate(ranked_ids)}
        for dashboard in dashboards:
            dashboard.rank = new_ranks.get(dashboard.id)
        await session.commit()
        for dashboard in dashboards:
            await session.refresh(dashboard)
        return [_response(dashboard) for dashboard in dashboards]
