"""Where sizing studies are kept (Postgres in production, in memory in tests)."""

from typing import Protocol

from optimizer.schemas.sizing import SizingResult, Study, StudyInputs, StudySummary


class StudyStore(Protocol):
    async def list_studies(self) -> list[StudySummary]: ...

    async def get(self, study_id: int) -> Study | None: ...

    async def create(self, name: str, inputs: StudyInputs) -> Study: ...

    async def replace(self, study_id: int, name: str, inputs: StudyInputs) -> Study | None:
        """New name and inputs; clears the last result. None when the study doesn't exist."""
        ...

    async def set_result(self, study_id: int, result: SizingResult) -> Study | None: ...

    async def delete(self, study_id: int) -> bool: ...

    async def studies_using_tariff(self, tariff_id: int) -> list[int]:
        """Ids of the studies whose inputs name this tariff (any version)."""
        ...
