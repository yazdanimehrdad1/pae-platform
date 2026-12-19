"""SizingService: studies (stored), their checklist, and a run: load the profile the study names
(backend-ot's historian, or the samples the user entered), size it, store the result."""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from optimizer.constants.sizing import (
    SIZING_HISTORIAN_CHUNK,
    SIZING_HISTORIAN_CHUNK_MAX_POINTS,
)
from optimizer.interfaces.historian_source import HistorianSource
from optimizer.interfaces.study_store import StudyStore
from optimizer.schemas.sizing import (
    Checklist,
    HistorianComponent,
    HistorianProfileSource,
    ManualProfileSource,
    Study,
    StudyInputs,
    StudySummary,
)
from optimizer.sizing.checklist import build_checklist
from optimizer.sizing.profile import (
    Profile,
    build_profile,
    kw_factor,
    slot_means,
    sum_components,
)
from optimizer.sizing.run import run_sizing
from optimizer.utils.exceptions import NotFoundError, SizingInputError, StudyNotReadyError


class SizingService:
    def __init__(
        self,
        store: StudyStore,
        historian: HistorianSource,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._store = store
        self._historian = historian
        self._clock = clock

    async def list_studies(self) -> list[StudySummary]:
        return await self._store.list_studies()

    async def get(self, study_id: int) -> Study:
        study = await self._store.get(study_id)
        if study is None:
            raise NotFoundError(f"no sizing study {study_id}")
        return study

    async def create(self, name: str, inputs: StudyInputs) -> Study:
        return await self._store.create(name, inputs)

    async def replace(self, study_id: int, name: str, inputs: StudyInputs) -> Study:
        study = await self._store.replace(study_id, name, inputs)
        if study is None:
            raise NotFoundError(f"no sizing study {study_id}")
        return study

    async def delete(self, study_id: int) -> None:
        if not await self._store.delete(study_id):
            raise NotFoundError(f"no sizing study {study_id}")

    async def checklist(self, study_id: int) -> Checklist:
        return build_checklist((await self.get(study_id)).inputs)

    async def run(self, study_id: int, access_token: str | None) -> Study:
        study = await self.get(study_id)
        inputs = study.inputs
        checklist = build_checklist(inputs)
        missing = [item.label for item in checklist.items if item.status == "missing"]
        if missing or not (inputs.load and inputs.tariff and inputs.battery and inputs.finance):
            raise StudyNotReadyError("the study still needs: " + ", ".join(missing))
        tariff, battery, finance = inputs.tariff, inputs.battery, inputs.finance

        if inputs.load.kind == "historian":
            profile, site_timezone = await self._historian_profile(inputs.load, access_token)
        else:
            profile, site_timezone = _manual_profile(inputs.load), "UTC"
        timezone = _checked_zone(inputs.timezone or site_timezone)

        result = await asyncio.to_thread(
            run_sizing,
            profile,
            timezone,
            tariff,
            battery,
            finance,
            inputs.candidates,
            self._clock(),
        )
        stored = await self._store.set_result(study_id, result)
        if stored is None:
            raise NotFoundError(f"sizing study {study_id} was deleted during the run")
        return stored

    async def _historian_profile(
        self, source: HistorianProfileSource, access_token: str | None
    ) -> tuple[Profile, str]:
        site = await self._historian.get_site(source.site_id, access_token)
        if site is None:
            raise SizingInputError(f"backend-ot has no site {source.site_id}")
        components = [
            await self._component_slots(source, component, access_token)
            for component in source.components
        ]
        profile = build_profile(sum_components(components), source.start, source.end)
        if profile is None:
            raise SizingInputError(
                "no readings in that window for every chosen point: pick another window or points"
            )
        return profile, site.timezone

    async def _component_slots(
        self,
        source: HistorianProfileSource,
        component: HistorianComponent,
        access_token: str | None,
    ) -> dict[datetime, float]:
        samples: list[tuple[datetime, float]] = []
        chunk_start = source.start
        while chunk_start < source.end:
            chunk_end = min(chunk_start + SIZING_HISTORIAN_CHUNK, source.end)
            response = await self._historian.timeseries(
                source.site_id,
                component.device_id,
                component.point_id,
                chunk_start,
                chunk_end,
                SIZING_HISTORIAN_CHUNK_MAX_POINTS,
                access_token,
            )
            series = response.readings.get(str(component.point_id))
            if series is not None:
                factor = kw_factor(series.unit)
                if factor is None:
                    raise SizingInputError(
                        f"point {component.label or series.name} is in '{series.unit or 'no unit'}'"
                        ", not a power unit (W, kW or MW)"
                    )
                for reading in series.timeseries:
                    moment = (
                        reading.time if reading.time.tzinfo else reading.time.replace(tzinfo=UTC)
                    )
                    # Each chunk owns [start, end): no double count at a seam.
                    if reading.value is not None and chunk_start <= moment < chunk_end:
                        samples.append((moment, reading.value * factor * component.sign))
            chunk_start = chunk_end
        return slot_means(samples)


def _manual_profile(source: ManualProfileSource) -> Profile:
    profile = build_profile(slot_means((sample.time, sample.kw) for sample in source.samples))
    if profile is None:
        raise SizingInputError("the entered profile has no samples")
    return profile


def _checked_zone(name: str) -> str:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise SizingInputError(f"unknown time zone '{name}'") from error
    return name
