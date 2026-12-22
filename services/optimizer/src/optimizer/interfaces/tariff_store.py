"""Where the tariff library is kept (Postgres in production, in memory in tests)."""

from typing import Protocol

from optimizer.schemas.tariffs import Tariff, TariffBody, TariffSource, TariffSummary, TariffVersion


class TariffStore(Protocol):
    async def list_tariffs(self) -> list[TariffSummary]: ...

    async def get(self, tariff_id: int) -> Tariff | None: ...

    async def get_version(self, tariff_id: int, version: int) -> TariffVersion | None: ...

    async def create(self, name: str, source: TariffSource, body: TariffBody, note: str) -> Tariff:
        """A new tariff with version 1."""
        ...

    async def add_version(
        self, tariff_id: int, body: TariffBody, note: str, name: str | None = None
    ) -> Tariff | None:
        """Store `body` as the next version (and rename when `name` is given). None when the
        tariff doesn't exist."""
        ...

    async def rename(self, tariff_id: int, name: str) -> Tariff | None: ...

    async def delete(self, tariff_id: int) -> bool:
        """Deletes the tariff and every version."""
        ...
