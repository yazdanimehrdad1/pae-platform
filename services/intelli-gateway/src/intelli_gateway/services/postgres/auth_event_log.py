"""PostgresAuthEventLog: the auth event log (migrations 013_roles_sites_mfa and
014_auth_events_retention), kept 30 days, pruned daily (utils/refresh_job.py)."""

from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, MetaData, Table, Text, delete, insert, select
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.schemas.users import AuthEvent, StoredAuthEvent

metadata = MetaData()
auth_events_table = Table(
    "auth_events",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
    Column("action", Text(), nullable=False),
    Column("actor_user_id", BigInteger()),
    Column("target_user_id", BigInteger()),
    Column("actor_role", Text()),
    Column("detail", Text(), nullable=False),
    Column("client_ip", Text(), nullable=False),
)


class PostgresAuthEventLog:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def record(self, event: AuthEvent) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(insert(auth_events_table).values(event.model_dump()))

    async def list_events(
        self, before_id: int | None = None, limit: int = 100
    ) -> list[StoredAuthEvent]:
        query = select(auth_events_table).order_by(auth_events_table.c.id.desc()).limit(limit)
        if before_id is not None:
            query = query.where(auth_events_table.c.id < before_id)
        async with self._engine.connect() as connection:
            result = await connection.execute(query)
            return [StoredAuthEvent.model_validate(dict(row)) for row in result.mappings()]

    async def prune_older_than(self, cutoff: datetime) -> int:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                delete(auth_events_table).where(auth_events_table.c.occurred_at < cutoff)
            )
            return result.rowcount
