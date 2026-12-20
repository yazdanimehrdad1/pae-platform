"""TariffStore in memory (tests)."""

from datetime import UTC, datetime

from optimizer.schemas.tariffs import (
    Tariff,
    TariffBody,
    TariffSource,
    TariffSummary,
    TariffVersion,
    TariffVersionInfo,
)
from optimizer.services.postgres.tariff_store import descriptive_columns


class InMemoryTariffStore:
    def __init__(self) -> None:
        self._summaries: dict[int, TariffSummary] = {}
        self._versions: dict[int, list[TariffVersion]] = {}
        self._next_id = 1

    async def list_tariffs(self) -> list[TariffSummary]:
        return sorted(self._summaries.values(), key=lambda item: item.updated_at, reverse=True)

    async def get(self, tariff_id: int) -> Tariff | None:
        summary = self._summaries.get(tariff_id)
        if summary is None:
            return None
        versions = self._versions[tariff_id]
        current = next(item for item in versions if item.version == summary.current_version)
        return Tariff(
            **summary.model_dump(),
            body=current.body,
            versions=[
                TariffVersionInfo(version=item.version, created_at=item.created_at, note=item.note)
                for item in sorted(versions, key=lambda item: item.version, reverse=True)
            ],
        )

    async def get_version(self, tariff_id: int, version: int) -> TariffVersion | None:
        summary = self._summaries.get(tariff_id)
        if summary is None:
            return None
        match = [item for item in self._versions[tariff_id] if item.version == version]
        return match[0].model_copy(update={"name": summary.name}) if match else None

    async def create(self, name: str, source: TariffSource, body: TariffBody, note: str) -> Tariff:
        now = datetime.now(UTC)
        tariff_id = self._next_id
        self._next_id += 1
        self._summaries[tariff_id] = TariffSummary(
            id=tariff_id,
            name=name,
            source=source,
            current_version=1,
            created_at=now,
            updated_at=now,
            **descriptive_columns(body),  # pyright: ignore[reportArgumentType]
        )
        self._versions[tariff_id] = [
            TariffVersion(
                tariff_id=tariff_id, name=name, version=1, created_at=now, note=note, body=body
            )
        ]
        tariff = await self.get(tariff_id)
        assert tariff is not None
        return tariff

    async def add_version(
        self, tariff_id: int, body: TariffBody, note: str, name: str | None = None
    ) -> Tariff | None:
        summary = self._summaries.get(tariff_id)
        if summary is None:
            return None
        now = datetime.now(UTC)
        version = summary.current_version + 1
        self._versions[tariff_id].append(
            TariffVersion(
                tariff_id=tariff_id,
                name=name or summary.name,
                version=version,
                created_at=now,
                note=note,
                body=body,
            )
        )
        self._summaries[tariff_id] = summary.model_copy(
            update={
                "current_version": version,
                "updated_at": now,
                "name": name or summary.name,
                **descriptive_columns(body),
            }
        )
        return await self.get(tariff_id)

    async def rename(self, tariff_id: int, name: str) -> Tariff | None:
        summary = self._summaries.get(tariff_id)
        if summary is None:
            return None
        self._summaries[tariff_id] = summary.model_copy(
            update={"name": name, "updated_at": datetime.now(UTC)}
        )
        return await self.get(tariff_id)

    async def delete(self, tariff_id: int) -> bool:
        self._versions.pop(tariff_id, None)
        return self._summaries.pop(tariff_id, None) is not None
