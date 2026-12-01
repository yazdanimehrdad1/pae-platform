"""PostgresLoadForecastRepository: each site's load source point and its load forecasts, in this
service's Postgres (SQLAlchemy 2 Core over asyncpg). Runs are stored and pruned like the PV
forecast's (services/postgres/forecast_repository.py): one forecast kept per interval, the one
current when it began."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    delete,
    insert,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.schemas.load_forecast import LoadForecast, LoadInterval, LoadSource

metadata = MetaData()
sources_table = Table(
    "load_forecast_sources",
    metadata,
    Column("site_id", Integer(), primary_key=True),
    Column("device_id", Integer(), nullable=False),
    Column("point_id", Integer(), nullable=False),
    Column("updated_by", Text(), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
runs_table = Table(
    "load_forecast_runs",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("site_id", Integer(), nullable=False),
    Column("method", Text(), nullable=False),
    Column("issued_at", DateTime(timezone=True), nullable=False),
    Column("resolution_minutes", Integer(), nullable=False),
)
intervals_table = Table(
    "load_forecast_intervals",
    metadata,
    Column("run_id", BigInteger(), ForeignKey("load_forecast_runs.id"), nullable=False),
    Column("site_id", Integer(), nullable=False),
    Column("issued_at", DateTime(timezone=True), nullable=False),
    Column("interval_start", DateTime(timezone=True), nullable=False),
    Column("interval_end", DateTime(timezone=True), nullable=False),
    Column("load_kw", Float(), nullable=False),
    Column("days_used", Integer(), nullable=False),
)

# Per interval, the newest run issued at or before the interval's start.
_AS_FORECAST_ROWS = text(
    """
    SELECT DISTINCT ON (interval_start) *
    FROM load_forecast_intervals
    WHERE site_id = :site_id
      AND interval_start >= :start
      AND interval_start < :end
      AND issued_at <= interval_start
    ORDER BY interval_start, issued_at DESC, run_id DESC
    """
)
_PRUNE_SUPERSEDED = text(
    """
    DELETE FROM load_forecast_intervals
    WHERE site_id = :site_id AND interval_start >= :issued_at AND issued_at <= :issued_at
    """
)
_DELETE_EMPTY_RUNS = text(
    """
    DELETE FROM load_forecast_runs AS runs
    WHERE runs.site_id = :site_id
      AND NOT EXISTS (
          SELECT 1 FROM load_forecast_intervals AS intervals WHERE intervals.run_id = runs.id
      )
    """
)


def _source(row: RowMapping) -> LoadSource:
    return LoadSource.model_validate({key: row[key] for key in LoadSource.model_fields})


class PostgresLoadForecastRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    # --- sources ---

    async def get_source(self, site_id: int) -> LoadSource | None:
        query = select(sources_table).where(sources_table.c.site_id == site_id)
        async with self._engine.connect() as connection:
            row = (await connection.execute(query)).mappings().first()
        return _source(row) if row is not None else None

    async def list_sources(self) -> list[LoadSource]:
        query = select(sources_table).order_by(sources_table.c.site_id)
        async with self._engine.connect() as connection:
            rows = (await connection.execute(query)).mappings().all()
        return [_source(row) for row in rows]

    async def set_source(self, source: LoadSource) -> None:
        values = source.model_dump()
        statement = pg_insert(sources_table).values(**values)
        statement = statement.on_conflict_do_update(
            index_elements=[sources_table.c.site_id],
            set_={key: statement.excluded[key] for key in values if key != "site_id"},
        )
        async with self._engine.begin() as connection:
            await connection.execute(statement)

    async def delete_source(self, site_id: int) -> bool:
        async with self._engine.begin() as connection:
            deleted = await connection.execute(
                delete(sources_table).where(sources_table.c.site_id == site_id)
            )
            await connection.execute(delete(runs_table).where(runs_table.c.site_id == site_id))
        return deleted.rowcount > 0

    # --- forecasts ---

    async def save(self, forecast: LoadForecast) -> None:
        site = {"site_id": forecast.site_id}
        async with self._engine.begin() as connection:
            await connection.execute(_PRUNE_SUPERSEDED, site | {"issued_at": forecast.issued_at})
            await connection.execute(_DELETE_EMPTY_RUNS, site)
            run_id = (
                await connection.execute(
                    insert(runs_table)
                    .values(
                        site_id=forecast.site_id,
                        method=forecast.method,
                        issued_at=forecast.issued_at,
                        resolution_minutes=forecast.resolution_minutes,
                    )
                    .returning(runs_table.c.id)
                )
            ).scalar_one()
            rows = [
                {
                    "run_id": int(run_id),
                    "site_id": forecast.site_id,
                    "issued_at": forecast.issued_at,
                    "interval_start": interval.interval_start,
                    "interval_end": interval.interval_end,
                    "load_kw": interval.load_kw,
                    "days_used": interval.days_used,
                }
                for interval in forecast.intervals
            ]
            if rows:
                await connection.execute(insert(intervals_table), rows)

    async def as_forecast(
        self, site_id: int, start: datetime, end: datetime
    ) -> LoadForecast | None:
        params = {"site_id": site_id, "start": start, "end": end}
        async with self._engine.connect() as connection:
            rows = (await connection.execute(_AS_FORECAST_ROWS, params)).mappings().all()
            if not rows:
                return None
            run = (
                (
                    await connection.execute(
                        select(runs_table)
                        .where(runs_table.c.id.in_({row["run_id"] for row in rows}))
                        .order_by(runs_table.c.issued_at.desc(), runs_table.c.id.desc())
                        .limit(1)
                    )
                )
                .mappings()
                .one()
            )
        return LoadForecast(
            site_id=run["site_id"],
            method=run["method"],
            issued_at=run["issued_at"],
            resolution_minutes=run["resolution_minutes"],
            intervals=tuple(
                LoadInterval(
                    interval_start=row["interval_start"],
                    interval_end=row["interval_end"],
                    load_kw=row["load_kw"],
                    days_used=row["days_used"],
                )
                for row in rows
            ),
        )

    async def delete_issued_before(self, cutoff: datetime) -> int:
        async with self._engine.begin() as connection:
            deleted = await connection.execute(
                delete(runs_table).where(runs_table.c.issued_at < cutoff)
            )
        return deleted.rowcount

    async def aclose(self) -> None:
        await self._engine.dispose()
