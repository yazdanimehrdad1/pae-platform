"""PostgresAskLimiter: per-user ask limits in this service's Postgres (SQLAlchemy 2 Core over
asyncpg), so every instance of the service shares them. Tables from migration 010_ask_limits.

`start` runs in one transaction that first locks the user's row (FOR NO KEY UPDATE, so other
tables' foreign keys to it aren't blocked): two instances starting asks for the same user at
the same moment take turns, and the count and the lease can't both be passed at once."""

import logging
import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, MetaData, Table, Text, delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.schemas.ask_limits import ASK_QUOTA_WINDOW, AskAdmission, AskLimits

logger = logging.getLogger(__name__)

metadata = MetaData()
users_table = Table("users", metadata, Column("id", BigInteger(), primary_key=True))
events_table = Table(
    "ask_events",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("user_id", BigInteger(), nullable=False),
    Column("site_id", Integer(), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)
leases_table = Table(
    "ask_leases",
    metadata,
    Column("user_id", BigInteger(), primary_key=True),
    Column("token", Text(), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
)


class PostgresAskLimiter:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def start(
        self, user_id: int, site_id: int, at: datetime, limits: AskLimits
    ) -> AskAdmission:
        async with self._engine.begin() as connection:
            await connection.execute(
                select(users_table.c.id)
                .where(users_table.c.id == user_id)
                .with_for_update(key_share=True)
            )
            lease_expires_at = (
                await connection.execute(
                    select(leases_table.c.expires_at).where(leases_table.c.user_id == user_id)
                )
            ).scalar_one_or_none()
            if lease_expires_at is not None and lease_expires_at > at:
                return AskAdmission(allowed=False, refusal="busy", retry_at=lease_expires_at)

            if limits.quota_per_hour > 0:
                started = list(
                    (
                        await connection.execute(
                            select(events_table.c.created_at)
                            .where(
                                events_table.c.user_id == user_id,
                                events_table.c.created_at > at - ASK_QUOTA_WINDOW,
                            )
                            .order_by(events_table.c.created_at)
                        )
                    ).scalars()
                )
                if len(started) >= limits.quota_per_hour:
                    # Allowed again once enough of them are an hour old to leave one free.
                    frees_a_slot = started[len(started) - limits.quota_per_hour]
                    return AskAdmission(
                        allowed=False, refusal="quota", retry_at=frees_a_slot + ASK_QUOTA_WINDOW
                    )

            token = uuid.uuid4().hex
            await connection.execute(
                events_table.insert().values(user_id=user_id, site_id=site_id, created_at=at)
            )
            upsert = pg_insert(leases_table).values(
                user_id=user_id, token=token, expires_at=at + limits.lease
            )
            await connection.execute(
                upsert.on_conflict_do_update(
                    index_elements=[leases_table.c.user_id],
                    set_={"token": upsert.excluded.token, "expires_at": upsert.excluded.expires_at},
                )
            )
            return AskAdmission(allowed=True, lease_token=token)

    async def finish(self, user_id: int, lease_token: str) -> None:
        try:
            async with self._engine.begin() as connection:
                await connection.execute(
                    delete(leases_table).where(
                        leases_table.c.user_id == user_id, leases_table.c.token == lease_token
                    )
                )
        except (OSError, DBAPIError) as error:
            # The ask itself is done; its lease expires on its own.
            logger.warning(
                "ask_lease_not_released",
                extra={"fields": {"user_id": user_id, "error": type(error).__name__}},
            )
