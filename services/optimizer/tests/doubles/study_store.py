"""StudyStore in memory (tests)."""

from datetime import UTC, datetime

from optimizer.schemas.sizing import SizingResult, Study, StudyInputs, StudySummary
from optimizer.services.postgres.study_store import site_id_of


class InMemoryStudyStore:
    def __init__(self) -> None:
        self._studies: dict[int, Study] = {}
        self._next_id = 1

    async def list_studies(self) -> list[StudySummary]:
        return [
            StudySummary(
                id=study.id,
                name=study.name,
                site_id=study.site_id,
                created_at=study.created_at,
                updated_at=study.updated_at,
                ran_at=study.result.ran_at if study.result else None,
            )
            for study in sorted(self._studies.values(), key=lambda s: s.updated_at, reverse=True)
        ]

    async def get(self, study_id: int) -> Study | None:
        return self._studies.get(study_id)

    async def create(self, name: str, inputs: StudyInputs) -> Study:
        now = datetime.now(UTC)
        study = Study(
            id=self._next_id,
            name=name,
            site_id=site_id_of(inputs),
            inputs=inputs,
            result=None,
            created_at=now,
            updated_at=now,
        )
        self._studies[study.id] = study
        self._next_id += 1
        return study

    async def replace(self, study_id: int, name: str, inputs: StudyInputs) -> Study | None:
        study = self._studies.get(study_id)
        if study is None:
            return None
        updated = study.model_copy(
            update={
                "name": name,
                "site_id": site_id_of(inputs),
                "inputs": inputs,
                "result": None,
                "updated_at": datetime.now(UTC),
            }
        )
        self._studies[study_id] = updated
        return updated

    async def set_result(self, study_id: int, result: SizingResult) -> Study | None:
        study = self._studies.get(study_id)
        if study is None:
            return None
        updated = study.model_copy(update={"result": result})
        self._studies[study_id] = updated
        return updated

    async def delete(self, study_id: int) -> bool:
        return self._studies.pop(study_id, None) is not None

    async def studies_using_tariff(self, tariff_id: int) -> list[int]:
        return sorted(
            study.id
            for study in self._studies.values()
            if study.inputs.tariff is not None and study.inputs.tariff.tariff_id == tariff_id
        )
