"""PostgresLoginLimiter: login attempt limits in this service's Postgres (SQLAlchemy 2 Core over
asyncpg), so every instance of the service shares them. Table from migration 011_login_attempts.

`start` runs in one transaction under a transaction-scoped advisory lock on the account key:
parallel attempts at the same account take turns, so a burst can't all pass the count at once.
The per-IP count is not locked (a burst across many accounts from one address can overshoot it
slightly); nginx and, on prod, Cloud Armor also limit per address."""

from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, MetaData, Table, Text, delete, func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.schemas.login_limits import LoginAdmission, LoginLimits

metadata = MetaData()
attempts_table = Table(
    "login_attempts",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("account_key", Text(), nullable=False),
    Column("client_ip", Text(), nullable=False),
    Column("attempted_at", DateTime(timezone=True), nullable=False),
)


class PostgresLoginLimiter:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def start(
        self, account_key: str, client_ip: str, at: datetime, limits: LoginLimits
    ) -> LoginAdmission:
        since = at - limits.window
        async with self._engine.begin() as connection:
            await connection.execute(select(func.pg_advisory_xact_lock(func.hashtext(account_key))))
            await connection.execute(
                delete(attempts_table).where(attempts_table.c.attempted_at <= since)
            )
            retry_at: datetime | None = None
            for column, value, limit in (
                (attempts_table.c.account_key, account_key, limits.max_per_account),
                (attempts_table.c.client_ip, client_ip, limits.max_per_ip),
            ):
                times = list(
                    (
                        await connection.execute(
                            select(attempts_table.c.attempted_at)
                            .where(column == value, attempts_table.c.attempted_at > since)
                            .order_by(attempts_table.c.attempted_at)
                        )
                    ).scalars()
                )
                if len(times) >= limit:
                    # Allowed again once enough of them leave the window to free one slot.
                    frees_a_slot = times[len(times) - limit] + limits.window
                    retry_at = frees_a_slot if retry_at is None else max(retry_at, frees_a_slot)
            if retry_at is not None:
                return LoginAdmission(allowed=False, retry_at=retry_at)
            await connection.execute(
                attempts_table.insert().values(
                    account_key=account_key, client_ip=client_ip, attempted_at=at
                )
            )
            return LoginAdmission(allowed=True)

    async def succeeded(self, account_key: str) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                delete(attempts_table).where(attempts_table.c.account_key == account_key)
            )
