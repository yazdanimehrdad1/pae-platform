"""TariffService: the tariff library. Versions are immutable: editing or refreshing a tariff adds
a version (unless the body didn't change), and studies keep the version they pinned until the
user moves them. A tariff some study uses can't be deleted."""

from collections.abc import Callable
from datetime import UTC, datetime

from optimizer.constants.tariffs import TARIFF_NAME_MAX_LENGTH
from optimizer.interfaces.study_store import StudyStore
from optimizer.interfaces.tariff_store import TariffStore
from optimizer.schemas.intelli_gateway import GatewayUtilityRate
from optimizer.schemas.tariffs import Tariff, TariffBody, TariffSummary, TariffVersion
from optimizer.tariffs.from_gateway import body_from_gateway
from optimizer.utils.exceptions import NotFoundError, TariffInUseError


def same_content(first: TariffBody, second: TariffBody) -> bool:
    """Equal bodies, ignoring when a URDB copy was fetched."""
    exclude = {"urdb": {"fetched_at"}}
    return first.model_dump(exclude=exclude) == second.model_dump(exclude=exclude)


def default_name(rate: GatewayUtilityRate) -> str:
    return f"{rate.utility} {rate.name}".strip()[:TARIFF_NAME_MAX_LENGTH] or rate.label


class TariffService:
    def __init__(
        self,
        store: TariffStore,
        studies: StudyStore,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._store = store
        self._studies = studies
        self._clock = clock

    async def list_tariffs(self) -> list[TariffSummary]:
        return await self._store.list_tariffs()

    async def get(self, tariff_id: int) -> Tariff:
        tariff = await self._store.get(tariff_id)
        if tariff is None:
            raise NotFoundError(f"no tariff {tariff_id}")
        return tariff

    async def get_version(self, tariff_id: int, version: int) -> TariffVersion:
        found = await self._store.get_version(tariff_id, version)
        if found is None:
            raise NotFoundError(f"tariff {tariff_id} has no version {version}")
        return found

    async def create_manual(self, name: str, body: TariffBody) -> Tariff:
        return await self._store.create(name, "manual", body, "Entered by hand")

    async def import_urdb(self, name: str | None, rate: GatewayUtilityRate) -> Tariff:
        body = body_from_gateway(rate)
        return await self._store.create(
            name or default_name(rate), "urdb", body, f"Imported from URDB rate {rate.label}"
        )

    async def refresh_urdb(self, tariff_id: int, rate: GatewayUtilityRate) -> Tariff:
        """A fresh copy of the tariff's URDB rate, or of the rate that replaced it: a new version
        when anything but the fetch time changed."""
        current = await self.get(tariff_id)
        body = body_from_gateway(rate)
        if same_content(current.body, body):
            return current
        note = (
            f"Refreshed from URDB rate {rate.label}"
            if rate.label == current.urdb_label
            else f"Switched to URDB rate {rate.label}"
        )
        updated = await self._store.add_version(tariff_id, body, note)
        if updated is None:
            raise NotFoundError(f"no tariff {tariff_id}")
        return updated

    async def edit(self, tariff_id: int, name: str, body: TariffBody) -> Tariff:
        current = await self.get(tariff_id)
        if same_content(current.body, body):
            if name == current.name:
                return current
            updated = await self._store.rename(tariff_id, name)
        else:
            updated = await self._store.add_version(tariff_id, body, "Edited by hand", name)
        if updated is None:
            raise NotFoundError(f"no tariff {tariff_id}")
        return updated

    async def delete(self, tariff_id: int) -> None:
        users = await self._studies.studies_using_tariff(tariff_id)
        if users:
            raise TariffInUseError(
                "studies still use this tariff: " + ", ".join(str(study) for study in users)
            )
        if not await self._store.delete(tariff_id):
            raise NotFoundError(f"no tariff {tariff_id}")
