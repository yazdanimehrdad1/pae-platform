"""PostgresStudyStore: sizing studies in this service's Postgres (SQLAlchemy 2 Core over
asyncpg). Inputs and the result are JSON documents, validated by the schemas on the way in and
out."""

from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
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
from sqlalchemy.ext.asyncio import AsyncEngine

from optimizer.schemas.sizing import SizingResult, Study, StudyInputs, StudySummary

metadata = MetaData()
studies_table = Table(
    "sizing_studies",
    metadata,
    Column("id", BigInteger(), primary_key=True, autoincrement=True),
    Column("name", Text(), nullable=False),
    Column("site_id", Integer(), nullable=True),
    Column("inputs", JSONB(), nullable=False),
    Column("result", JSONB(), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)


def site_id_of(inputs: StudyInputs) -> int | None:
    return (
        inputs.load.site_id if inputs.load is not None and inputs.load.kind == "historian" else None
    )


def _study(row: RowMapping) -> Study:
    result = row["result"]
    return Study(
        id=row["id"],
        name=row["name"],
        site_id=row["site_id"],
        inputs=StudyInputs.model_validate(row["inputs"]),
        result=SizingResult.model_validate(result) if result is not None else None,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class PostgresStudyStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def list_studies(self) -> list[StudySummary]:
        query = select(
            studies_table.c.id,
            studies_table.c.name,
            studies_table.c.site_id,
            studies_table.c.created_at,
            studies_table.c.updated_at,
            studies_table.c.result["ran_at"].astext.label("ran_at"),
        ).order_by(studies_table.c.updated_at.desc())
        async with self._engine.connect() as connection:
            rows = (await connection.execute(query)).mappings().all()
        return [
            StudySummary(
                id=row["id"],
                name=row["name"],
                site_id=row["site_id"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                ran_at=datetime.fromisoformat(row["ran_at"]) if row["ran_at"] else None,
            )
            for row in rows
        ]

    async def get(self, study_id: int) -> Study | None:
        async with self._engine.connect() as connection:
            row = (
                (
                    await connection.execute(
                        select(studies_table).where(studies_table.c.id == study_id)
                    )
                )
                .mappings()
                .first()
            )
        return _study(row) if row is not None else None

    async def create(self, name: str, inputs: StudyInputs) -> Study:
        now = datetime.now(UTC)
        statement = (
            insert(studies_table)
            .values(
                name=name,
                site_id=site_id_of(inputs),
                inputs=inputs.model_dump(mode="json"),
                result=None,
                created_at=now,
                updated_at=now,
            )
            .returning(studies_table)
        )
        async with self._engine.begin() as connection:
            row = (await connection.execute(statement)).mappings().one()
        return _study(row)

    async def replace(self, study_id: int, name: str, inputs: StudyInputs) -> Study | None:
        statement = (
            update(studies_table)
            .where(studies_table.c.id == study_id)
            .values(
                name=name,
                site_id=site_id_of(inputs),
                inputs=inputs.model_dump(mode="json"),
                result=None,
                updated_at=datetime.now(UTC),
            )
            .returning(studies_table)
        )
        async with self._engine.begin() as connection:
            row = (await connection.execute(statement)).mappings().first()
        return _study(row) if row is not None else None

    async def set_result(self, study_id: int, result: SizingResult) -> Study | None:
        statement = (
            update(studies_table)
            .where(studies_table.c.id == study_id)
            .values(result=result.model_dump(mode="json"))
            .returning(studies_table)
        )
        async with self._engine.begin() as connection:
            row = (await connection.execute(statement)).mappings().first()
        return _study(row) if row is not None else None

    async def delete(self, study_id: int) -> bool:
        async with self._engine.begin() as connection:
            result = await connection.execute(
                delete(studies_table).where(studies_table.c.id == study_id)
            )
        return result.rowcount > 0

    async def studies_using_tariff(self, tariff_id: int) -> list[int]:
        query = (
            select(studies_table.c.id)
            .where(studies_table.c.inputs["tariff"]["tariff_id"].astext == str(tariff_id))
            .order_by(studies_table.c.id)
        )
        async with self._engine.connect() as connection:
            return [int(row) for row in (await connection.execute(query)).scalars().all()]
