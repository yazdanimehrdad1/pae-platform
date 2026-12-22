"""Build the object graph from settings. Runtime uses real systems (this service's Postgres,
backend-ot over HTTP); tests pass their doubles (tests/doubles/) to create_app instead."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine

from optimizer.config import Settings
from optimizer.scheduling.service import SchedulingService
from optimizer.services.backend_ot.client import BackendOtClient
from optimizer.services.postgres.database import (
    create_database_engine,
    migrate,
    wait_for_database,
)
from optimizer.services.postgres.study_store import PostgresStudyStore
from optimizer.services.postgres.tariff_store import PostgresTariffStore
from optimizer.sizing.service import SizingService
from optimizer.tariffs.service import TariffService


@dataclass
class Services:
    sizing: SizingService
    tariffs: TariffService
    scheduling: SchedulingService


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
    studies = PostgresStudyStore(engine)
    tariff_store = PostgresTariffStore(engine)
    sizing = SizingService(studies, backend_ot, tariff_store)
    services = Services(
        sizing=sizing,
        tariffs=TariffService(tariff_store, studies),
        scheduling=SchedulingService(sizing, tariff_store),
    )
    return Runtime(services=services, engine=engine, backend_ot=backend_ot)
