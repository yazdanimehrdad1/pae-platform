"""SizingService: studies (stored), their checklist, and a run: load the profile the study names
(backend-ot's historian, or the samples the user entered), size it, store the result."""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from optimizer.constants.sizing import (
    SIZING_HISTORIAN_CHUNK,
    SIZING_HISTORIAN_CHUNK_MAX_POINTS,
    SIZING_PV_MIN_COVERAGE,
    SIZING_SLOT,
)
from optimizer.constants.typical_profiles import TYPICAL_LOAD_LABELS
from optimizer.constants.typical_pv import TYPICAL_PV_CLIMATE_LABELS
from optimizer.interfaces.historian_source import HistorianSource
from optimizer.interfaces.study_store import StudyStore
from optimizer.interfaces.tariff_store import TariffStore
from optimizer.schemas.formulation import SizingFormulation
from optimizer.schemas.sizing import (
    BatteryAssumptions,
    Checklist,
    FinanceAssumptions,
    HistorianComponent,
    HistorianProfileSource,
    ManualProfileSource,
    ProfilePreview,
    ProfileSource,
    PvSource,
    Study,
    StudyInputs,
    StudySummary,
)
from optimizer.schemas.tariffs import TariffVersion
from optimizer.sizing.checklist import build_checklist
from optimizer.sizing.formulation import describe_sizing
from optimizer.sizing.preview import profile_preview
from optimizer.sizing.profile import (
    Profile,
    build_profile,
    kw_factor,
    slot_means,
    sum_components,
)
from optimizer.sizing.run import run_sizing
from optimizer.sizing.typical_profile import typical_profile
from optimizer.sizing.typical_pv import typical_pv, zone_mismatch
from optimizer.utils.exceptions import (
    NotFoundError,
    SizingInputError,
    StudyNotReadyError,
    TariffInputError,
)


class SizingService:
    def __init__(
        self,
        store: StudyStore,
        historian: HistorianSource,
        tariffs: TariffStore,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._store = store
        self._historian = historian
        self._tariffs = tariffs
        self._clock = clock

    async def list_studies(self) -> list[StudySummary]:
        return await self._store.list_studies()

    async def get(self, study_id: int) -> Study:
        study = await self._store.get(study_id)
        if study is None:
            raise NotFoundError(f"no sizing study {study_id}")
        return study

    async def formulation(self, study_id: int) -> SizingFormulation:
        """The study's last run written out: sizes tried, dispatch rules, selection rule."""
        study = await self.get(study_id)
        billed = study.result.tariff if study.result is not None else None
        version = (
            None
            if billed is None
            else await self._tariffs.get_version(billed.tariff_id, billed.version)
        )
        return describe_sizing(study, None if version is None else version.body)

    async def create(self, name: str, inputs: StudyInputs) -> Study:
        await self._check_tariff(inputs)
        return await self._store.create(name, inputs)

    async def replace(self, study_id: int, name: str, inputs: StudyInputs) -> Study:
        await self._check_tariff(inputs)
        study = await self._store.replace(study_id, name, inputs)
        if study is None:
            raise NotFoundError(f"no sizing study {study_id}")
        return study

    async def delete(self, study_id: int) -> None:
        if not await self._store.delete(study_id):
            raise NotFoundError(f"no sizing study {study_id}")

    async def checklist(self, study_id: int) -> Checklist:
        inputs = (await self.get(study_id)).inputs
        tariff, latest = await self._tariff_of(inputs)
        return build_checklist(inputs, tariff, latest)

    async def run(self, study_id: int, access_token: str | None) -> Study:
        study = await self.get(study_id)
        inputs = study.inputs
        tariff, latest = await self._tariff_of(inputs)
        checklist = build_checklist(inputs, tariff, latest)
        missing = [item.label for item in checklist.items if item.status == "missing"]
        if missing or inputs.load is None:
            raise StudyNotReadyError("the study still needs: " + ", ".join(missing))
        battery = inputs.battery or BatteryAssumptions()
        finance = inputs.finance or FinanceAssumptions()

        timezone, profile, pv, profile_notes = await self.profiles(
            inputs.timezone, inputs.load, inputs.pv, access_token
        )
        result = await asyncio.to_thread(
            run_sizing,
            profile,
            pv,
            timezone,
            tariff,
            battery,
            finance,
            inputs.candidates,
            inputs.grid,
            self._clock(),
            profile_notes,
        )
        stored = await self._store.set_result(study_id, result)
        if stored is None:
            raise NotFoundError(f"sizing study {study_id} was deleted during the run")
        return stored

    async def preview(
        self,
        entered_timezone: str | None,
        load_source: ProfileSource,
        pv_source: PvSource | None,
        access_token: str | None,
    ) -> ProfilePreview:
        """The profiles a run would use, summarised for the page's "Show my data"."""
        timezone, profile, pv, notes = await self.profiles(
            entered_timezone, load_source, pv_source, access_token
        )
        return await asyncio.to_thread(profile_preview, profile, pv, timezone, notes)

    async def profiles(
        self,
        entered_timezone: str | None,
        load_source: ProfileSource,
        pv_source: PvSource | None,
        access_token: str | None,
    ) -> tuple[str, Profile, Profile | None, list[str]]:
        """(billing zone, load, PV on the load's slots, notes on estimated profiles): what a run
        sizes against."""
        # The billing zone: the one entered, else the historian site's, else UTC.
        site_timezone: str | None = None
        if load_source.kind == "historian":
            site = await self._historian.get_site(load_source.site_id, access_token)
            site_timezone = site.timezone if site is not None else None
        elif pv_source is not None and pv_source.kind == "historian":
            site = await self._historian.get_site(pv_source.site_id, access_token)
            site_timezone = site.timezone if site is not None else None
        timezone = _checked_zone(entered_timezone or site_timezone or "UTC")

        profile_notes: list[str] = []
        if load_source.kind == "historian":
            profile = await self._historian_profile(load_source, access_token)
        elif load_source.kind == "manual":
            profile = _manual_profile(load_source)
        else:
            load = load_source
            profile = await asyncio.to_thread(
                typical_profile, load.load_type, load.min_kw, load.max_kw, load.year, timezone
            )
            profile_notes.append(
                f"The load is estimated: a typical {TYPICAL_LOAD_LABELS[load.load_type]} profile "
                f"from {load.min_kw:g} to {load.max_kw:g} kW, not metered data. Use the result "
                "as a first estimate; size from real data before buying."
            )

        pv: Profile | None = None
        if pv_source is not None and pv_source.kind == "typical":
            source = pv_source
            pv = await asyncio.to_thread(
                typical_pv,
                profile.start,
                len(profile.values_kw),
                source.capacity_kwp,
                source.latitude,
                source.longitude,
                source.climate,
                source.tilt_deg,
                source.azimuth_deg,
            )
            profile_notes.append(
                f"The PV is estimated: {source.capacity_kwp:g} kWp at {source.latitude:g}, "
                f"{source.longitude:g} with a generic {TYPICAL_PV_CLIMATE_LABELS[source.climate]} "
                "weather mix, not metered data. Size from real PV data, or a yield study, "
                "before buying."
            )
            mismatch = zone_mismatch(source.longitude, timezone)
            if mismatch is not None:
                profile_notes.append(mismatch)
        elif pv_source is not None:
            pv = await self._pv_profile(pv_source, profile, access_token)

        return timezone, profile, pv, profile_notes

    async def _check_tariff(self, inputs: StudyInputs) -> None:
        ref = inputs.tariff
        if ref is not None and await self._tariffs.get_version(ref.tariff_id, ref.version) is None:
            raise TariffInputError(f"tariff {ref.tariff_id} has no version {ref.version}")

    async def _tariff_of(self, inputs: StudyInputs) -> tuple[TariffVersion | None, int | None]:
        """The version the study names (None if none or gone) and that tariff's newest one."""
        ref = inputs.tariff
        if ref is None:
            return None, None
        version = await self._tariffs.get_version(ref.tariff_id, ref.version)
        current = await self._tariffs.get(ref.tariff_id)
        return version, current.current_version if current is not None else None

    async def _historian_slots(
        self, source: HistorianProfileSource, access_token: str | None
    ) -> dict[datetime, float]:
        site = await self._historian.get_site(source.site_id, access_token)
        if site is None:
            raise SizingInputError(f"backend-ot has no site {source.site_id}")
        components = [
            await self._component_slots(source, component, access_token)
            for component in source.components
        ]
        return sum_components(components)

    async def _historian_profile(
        self, source: HistorianProfileSource, access_token: str | None
    ) -> Profile:
        profile = build_profile(
            await self._historian_slots(source, access_token), source.start, source.end
        )
        if profile is None:
            raise SizingInputError(
                "no readings in that window for every chosen point: pick another window or points"
            )
        return profile

    async def _pv_profile(
        self,
        source: HistorianProfileSource | ManualProfileSource,
        load: Profile,
        access_token: str | None,
    ) -> Profile:
        """PV on the load's slots, interpolated between readings. Refused when the readings span
        too little of the load's dates; `missing_slots` counts the slots outside that span."""
        if source.kind == "historian":
            slots = await self._historian_slots(source, access_token)
        else:
            slots = slot_means((sample.time, sample.kw) for sample in source.samples)
        end = load.slot_start(len(load.values_kw))
        inside = [slot for slot in slots if load.start <= slot < end]
        pv = build_profile(slots, load.start, end)
        if pv is None or not inside:
            raise SizingInputError(
                "the PV data doesn't cover the load's dates: give PV for the load's period"
            )
        spanned = (max(inside) - min(inside)) // SIZING_SLOT + 1
        if spanned < SIZING_PV_MIN_COVERAGE * len(load.values_kw):
            raise SizingInputError(
                f"the PV data covers only {100 * spanned / len(load.values_kw):.0f}% of the "
                "load's dates: give PV for the load's period"
            )
        return Profile(
            start=pv.start, values_kw=pv.values_kw, missing_slots=len(load.values_kw) - spanned
        )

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
