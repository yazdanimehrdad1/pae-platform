"""Build the object graph from settings. Runtime uses real systems (this service's Postgres,
backend-ot over HTTP); tests pass their doubles (fake_data/) to create_app instead."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine

from optimizer.config import Settings
from optimizer.services.backend_ot.client import BackendOtClient
from optimizer.services.postgres.database import (
    create_database_engine,
    migrate,
    wait_for_database,
)
from optimizer.services.postgres.study_store import PostgresStudyStore
from optimizer.sizing.service import SizingService


@dataclass
class Services:
    sizing: SizingService


@dataclass
class Runtime:
    services: Services
    engine: AsyncEngine
    backend_ot: BackendOtClient

    async def aclose(self) -> None:
        await self.backend_ot.aclose()
        await self.engine.dispose()


async def build_runtime(settings: Settings) -> Runtime:
    engine = create_database_engine(settings.database_url)
    await wait_for_database(engine)
    await migrate(engine)
    backend_ot = BackendOtClient(settings.backend_ot_url, settings.backend_ot_timeout_s)
    sizing = SizingService(PostgresStudyStore(engine), backend_ot)
    return Runtime(services=Services(sizing=sizing), engine=engine, backend_ot=backend_ot)
