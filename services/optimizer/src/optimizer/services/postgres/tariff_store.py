"""PostgresTariffStore: the tariff library in this service's Postgres (SQLAlchemy 2 Core over
asyncpg). A version's body is a JSON document, validated by TariffBody on the way in and out;
adding a version bumps `tariffs.current_version` in the same transaction (row lock), so two
concurrent edits get consecutive versions."""

from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from optimizer.schemas.tariffs import (
    Tariff,
    TariffBody,
    TariffSource,
    TariffSummary,
    TariffVersion,
    TariffVersionInfo,
)

metadata = MetaData()
tariffs_table = Table(
    "tariffs",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("name", Text(), nullable=False),
    Column("source", Text(), nullable=False),
    Column("utility", Text(), nullable=False),
    Column("rate_name", Text(), nullable=False),
    Column("urdb_label", Text(), nullable=True),
    Column("current_version", Integer(), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
versions_table = Table(
    "tariff_versions",
    metadata,
    Column("tariff_id", BigInteger(), ForeignKey("tariffs.id"), primary_key=True),
    Column("version", Integer(), primary_key=True),
    Column("body", JSONB(), nullable=False),
    Column("note", Text(), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


def descriptive_columns(body: TariffBody) -> dict[str, str | None]:
    """The tariff row's copies of its current body (listed without loading every body)."""
    return {
        "utility": body.utility,
        "rate_name": body.rate_name,
        "urdb_label": body.urdb.label if body.urdb is not None else None,
    }


def _summary(row: RowMapping) -> TariffSummary:
    return TariffSummary(
        id=row["id"],
        name=row["name"],
        source=row["source"],
        utility=row["utility"],
        rate_name=row["rate_name"],
        urdb_label=row["urdb_label"],
        current_version=row["current_version"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class PostgresTariffStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def list_tariffs(self) -> list[TariffSummary]:
        async with self._engine.connect() as connection:
            rows = (
                (
                    await connection.execute(
                        select(tariffs_table).order_by(tariffs_table.c.updated_at.desc())
                    )
                )
                .mappings()
                .all()
            )
        return [_summary(row) for row in rows]

    async def get(self, tariff_id: int) -> Tariff | None:
        async with self._engine.connect() as connection:
            return await self._tariff(connection, tariff_id)

    async def get_version(self, tariff_id: int, version: int) -> TariffVersion | None:
        query = (
            select(versions_table, tariffs_table.c.name)
            .join(tariffs_table, tariffs_table.c.id == versions_table.c.tariff_id)
            .where(versions_table.c.tariff_id == tariff_id, versions_table.c.version == version)
        )
        async with self._engine.connect() as connection:
            row = (await connection.execute(query)).mappings().first()
        if row is None:
            return None
        return TariffVersion(
            tariff_id=row["tariff_id"],
            name=row["name"],
            version=row["version"],
            created_at=row["created_at"],
            note=row["note"],
            body=TariffBody.model_validate(row["body"]),
        )

    async def create(self, name: str, source: TariffSource, body: TariffBody, note: str) -> Tariff:
        now = datetime.now(UTC)
        async with self._engine.begin() as connection:
            tariff_id = (
                await connection.execute(
                    insert(tariffs_table)
                    .values(
                        name=name,
                        source=source,
                        current_version=1,
                        created_at=now,
                        updated_at=now,
                        **descriptive_columns(body),
                    )
                    .returning(tariffs_table.c.id)
                )
            ).scalar_one()
            await connection.execute(
                insert(versions_table).values(
                    tariff_id=tariff_id,
                    version=1,
                    body=body.model_dump(mode="json"),
                    note=note,
                    created_at=now,
                )
            )
            tariff = await self._tariff(connection, tariff_id)
        assert tariff is not None
        return tariff

    async def add_version(
        self, tariff_id: int, body: TariffBody, note: str, name: str | None = None
    ) -> Tariff | None:
        now = datetime.now(UTC)
        async with self._engine.begin() as connection:
            current = (
                await connection.execute(
                    select(tariffs_table.c.current_version)
                    .where(tariffs_table.c.id == tariff_id)
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if current is None:
                return None
            version = current + 1
            await connection.execute(
                insert(versions_table).values(
                    tariff_id=tariff_id,
                    version=version,
                    body=body.model_dump(mode="json"),
                    note=note,
                    created_at=now,
                )
            )
            values: dict[str, object] = {
                "current_version": version,
                "updated_at": now,
                **descriptive_columns(body),
            }
            if name is not None:
                values["name"] = name
            await connection.execute(
                update(tariffs_table).where(tariffs_table.c.id == tariff_id).values(**values)
            )
            return await self._tariff(connection, tariff_id)

    async def rename(self, tariff_id: int, name: str) -> Tariff | None:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                update(tariffs_table)
                .where(tariffs_table.c.id == tariff_id)
                .values(name=name, updated_at=datetime.now(UTC))
            )
            if result.rowcount == 0:
                return None
            return await self._tariff(connection, tariff_id)

    async def delete(self, tariff_id: int) -> bool:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                delete(tariffs_table).where(tariffs_table.c.id == tariff_id)
            )
        return result.rowcount > 0

    async def _tariff(self, connection: AsyncConnection, tariff_id: int) -> Tariff | None:
        row = (
            (await connection.execute(select(tariffs_table).where(tariffs_table.c.id == tariff_id)))
            .mappings()
            .first()
        )
        if row is None:
            return None
        versions = (
            (
                await connection.execute(
                    select(versions_table)
                    .where(versions_table.c.tariff_id == tariff_id)
                    .order_by(versions_table.c.version.desc())
                )
            )
            .mappings()
            .all()
        )
        current = next(item for item in versions if item["version"] == row["current_version"])
        return Tariff(
            **_summary(row).model_dump(),
            body=TariffBody.model_validate(current["body"]),
            versions=[
                TariffVersionInfo(
                    version=item["version"], created_at=item["created_at"], note=item["note"]
                )
                for item in versions
            ],
        )
