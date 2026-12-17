"""PostgresUserStore: users, their site grants and login sessions in this service's Postgres
(SQLAlchemy 2 Core over asyncpg). Tables from migrations 003_users and 013_roles_sites_mfa."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    MetaData,
    Table,
    Text,
    and_,
    delete,
    insert,
    or_,
    select,
    update,
)
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from sqlalchemy.sql.elements import ColumnElement

from intelli_gateway.schemas.users import NewUser, Role, StoredUser, UserSession
from intelli_gateway.utils.exceptions import ConflictError

metadata = MetaData()
users_table = Table(
    "users",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("email", Text(), nullable=False),
    Column("display_name", Text(), nullable=False),
    Column("password_hash", Text(), nullable=False),
    Column("role", Text(), nullable=False),
    Column("disabled", Boolean(), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("last_login_at", DateTime(timezone=True)),
    Column("all_sites", Boolean(), nullable=False),
    Column("totp_secret", Text()),
    Column("totp_pending_secret", Text()),
    Column("totp_last_step", BigInteger()),
)
grants_table = Table(
    "user_site_grants",
    metadata,
    Column("user_id", BigInteger(), ForeignKey("users.id"), primary_key=True),
    Column("site_id", BigInteger(), primary_key=True),
)
sessions_table = Table(
    "user_sessions",
    metadata,
    Column("token_hash", Text(), primary_key=True),
    Column("user_id", BigInteger(), ForeignKey("users.id"), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Column("user_agent", Text(), nullable=False),
    Column("client_ip", Text(), nullable=False),
)


def _user(row: RowMapping, site_ids: Sequence[int] = ()) -> StoredUser:
    return StoredUser.model_validate(
        dict(row)
        | {"site_ids": tuple(sorted(site_ids)), "mfa_enabled": row["totp_secret"] is not None}
    )


def _session(row: RowMapping) -> UserSession:
    return UserSession.model_validate(dict(row))


class PostgresUserStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def create_user(self, user: NewUser, created_at: datetime) -> StoredUser:
        values = user.model_dump(exclude={"site_ids"}) | {
            "disabled": False,
            "created_at": created_at,
        }
        try:
            async with self._engine.begin() as connection:
                result = await connection.execute(
                    insert(users_table).values(values).returning(*users_table.c)
                )
                row = result.mappings().one()
                await self._replace_grants(connection, row["id"], user.site_ids)
                return _user(row, user.site_ids)
        except IntegrityError as error:
            raise ConflictError(f"email '{user.email}' is taken") from error

    async def get_user(self, user_id: int) -> StoredUser | None:
        return await self._one_user(users_table.c.id == user_id)

    async def get_user_by_email(self, email: str) -> StoredUser | None:
        return await self._one_user(users_table.c.email == email)

    async def list_users(self) -> list[StoredUser]:
        async with self._engine.connect() as connection:
            result = await connection.execute(select(users_table).order_by(users_table.c.email))
            rows = list(result.mappings())
            grants = await self._grants(connection, [row["id"] for row in rows])
        return [_user(row, grants.get(row["id"], ())) for row in rows]

    async def update_user(self, user_id: int, display_name: str, role: Role) -> StoredUser | None:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                update(users_table)
                .where(users_table.c.id == user_id)
                .values(display_name=display_name, role=role)
                .returning(*users_table.c)
            )
            row = result.mappings().one_or_none()
        return await self.get_user(user_id) if row is not None else None

    async def set_site_access(self, user_id: int, all_sites: bool, site_ids: Sequence[int]) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                update(users_table).where(users_table.c.id == user_id).values(all_sites=all_sites)
            )
            await self._replace_grants(connection, user_id, site_ids)

    async def _one_user(self, condition: ColumnElement[bool]) -> StoredUser | None:
        async with self._engine.connect() as connection:
            result = await connection.execute(select(users_table).where(condition))
            row = result.mappings().one_or_none()
            if row is None:
                return None
            grants = await self._grants(connection, [row["id"]])
        return _user(row, grants.get(row["id"], ()))

    @staticmethod
    async def _grants(connection: AsyncConnection, user_ids: Sequence[int]) -> dict[int, list[int]]:
        if not user_ids:
            return {}
        result = await connection.execute(
            select(grants_table.c.user_id, grants_table.c.site_id).where(
                grants_table.c.user_id.in_(user_ids)
            )
        )
        grants: dict[int, list[int]] = {}
        for user_id, site_id in result.tuples():
            grants.setdefault(user_id, []).append(site_id)
        return grants

    @staticmethod
    async def _replace_grants(
        connection: AsyncConnection, user_id: int, site_ids: Sequence[int]
    ) -> None:
        await connection.execute(delete(grants_table).where(grants_table.c.user_id == user_id))
        if site_ids:
            await connection.execute(
                insert(grants_table),
                [{"user_id": user_id, "site_id": site_id} for site_id in sorted(set(site_ids))],
            )

    async def set_totp_pending(self, user_id: int, secret: str | None) -> None:
        await self._set_user(user_id, totp_pending_secret=secret)

    async def enable_totp(self, user_id: int, secret: str, last_step: int) -> None:
        await self._set_user(
            user_id, totp_secret=secret, totp_pending_secret=None, totp_last_step=last_step
        )

    async def disable_totp(self, user_id: int) -> None:
        await self._set_user(
            user_id, totp_secret=None, totp_pending_secret=None, totp_last_step=None
        )

    async def claim_totp_step(self, user_id: int, step: int) -> bool:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                update(users_table)
                .where(
                    users_table.c.id == user_id,
                    or_(
                        users_table.c.totp_last_step.is_(None), users_table.c.totp_last_step < step
                    ),
                )
                .values(totp_last_step=step)
            )
        return result.rowcount == 1

    async def _set_user(self, user_id: int, **values: object) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                update(users_table).where(users_table.c.id == user_id).values(**values)
            )

    async def set_last_login(self, user_id: int, at: datetime) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                update(users_table).where(users_table.c.id == user_id).values(last_login_at=at)
            )

    async def set_disabled(self, user_id: int, disabled: bool) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                update(users_table).where(users_table.c.id == user_id).values(disabled=disabled)
            )
            if disabled:
                await connection.execute(
                    delete(sessions_table).where(sessions_table.c.user_id == user_id)
                )

    async def set_password_hash(
        self, user_id: int, password_hash: str, keep_token_hash: str | None = None
    ) -> None:
        sessions = sessions_table.c.user_id == user_id
        if keep_token_hash is not None:
            sessions = and_(sessions, sessions_table.c.token_hash != keep_token_hash)
        async with self._engine.begin() as connection:
            await connection.execute(
                update(users_table)
                .where(users_table.c.id == user_id)
                .values(password_hash=password_hash)
            )
            await connection.execute(delete(sessions_table).where(sessions))

    async def create_session(self, session: UserSession) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(insert(sessions_table).values(session.model_dump()))

    async def get_session(self, token_hash: str) -> UserSession | None:
        async with self._engine.connect() as connection:
            result = await connection.execute(
                select(sessions_table).where(sessions_table.c.token_hash == token_hash)
            )
            row = result.mappings().one_or_none()
        return _session(row) if row is not None else None

    async def touch_session(
        self, token_hash: str, last_seen_at: datetime, expires_at: datetime
    ) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                update(sessions_table)
                .where(sessions_table.c.token_hash == token_hash)
                .values(last_seen_at=last_seen_at, expires_at=expires_at)
            )

    async def delete_session(self, token_hash: str) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                delete(sessions_table).where(sessions_table.c.token_hash == token_hash)
            )

    async def list_sessions(self, user_id: int) -> list[UserSession]:
        async with self._engine.connect() as connection:
            result = await connection.execute(
                select(sessions_table)
                .where(sessions_table.c.user_id == user_id)
                .order_by(sessions_table.c.last_seen_at.desc())
            )
            return [_session(row) for row in result.mappings()]

    async def end_sessions(self, user_id: int, keep_token_hash: str | None = None) -> int:
        condition = sessions_table.c.user_id == user_id
        if keep_token_hash is not None:
            condition = and_(condition, sessions_table.c.token_hash != keep_token_hash)
        async with self._engine.begin() as connection:
            result = await connection.execute(delete(sessions_table).where(condition))
        return result.rowcount

    async def delete_expired_sessions(self, now: datetime) -> int:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                delete(sessions_table).where(sessions_table.c.expires_at <= now)
            )
        return result.rowcount
