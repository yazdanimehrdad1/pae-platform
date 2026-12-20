"""What a study still needs before it can run, and what would make its answer better. Computed
from the inputs and the tariff version they name (no readings are read)."""

from optimizer.constants.sizing import SIZING_FULL_YEAR_DAYS, SIZING_MIN_HISTORY_DAYS
from optimizer.constants.typical_profiles import TYPICAL_LOAD_LABELS
from optimizer.constants.typical_pv import TYPICAL_PV_CLIMATE_LABELS
from optimizer.schemas.sizing import Checklist, ChecklistItem, StudyInputs
from optimizer.schemas.tariffs import TariffVersion
from optimizer.sizing.typical_pv import zone_mismatch
from optimizer.tariffs.bill import has_demand_charges


def build_checklist(
    inputs: StudyInputs, tariff: TariffVersion | None, latest_version: int | None
) -> Checklist:
    """`tariff`: the version the inputs name (None when they name none or it is gone);
    `latest_version`: that tariff's newest version."""
    items = [
        _load_item(inputs),
        _history_item(inputs),
        _tariff_item(inputs, tariff, latest_version),
        _pv_item(inputs),
        _grid_item(inputs),
        _battery_item(inputs),
        ChecklistItem(
            key="finance",
            label="Finance assumptions",
            status="ok",
            detail=(
                "Entered."
                if inputs.finance
                else "Defaults (15 years, 8%): used only for the NPV and payback."
            ),
        ),
        ChecklistItem(
            key="candidates",
            label="Sizes to compare",
            status="ok",
            detail=(
                f"{len(inputs.candidates.power_kw)} power x {len(inputs.candidates.energy_kwh)} "
                "energy sizes entered."
                if inputs.candidates.power_kw
                else "None entered: suggested from what the grid limits need."
                if _has_limits(inputs)
                else "None entered: suggested from the profile's peak (10-40%, 1-4 hours)."
            ),
        ),
    ]
    return Checklist(ready=all(item.status != "missing" for item in items), items=items)


def _load_item(inputs: StudyInputs) -> ChecklistItem:
    load = inputs.load
    if load is None:
        return ChecklistItem(
            key="load",
            label="Load profile",
            status="missing",
            detail=(
                "Pick the site's grid meter point in the historian (or load points, minus PV), "
                "or enter a profile of time and kW."
            ),
        )
    if load.kind == "historian":
        return ChecklistItem(
            key="load",
            label="Load profile",
            status="ok",
            detail=f"Historian: {len(load.components)} point(s) on site {load.site_id}.",
        )
    if load.kind == "typical" and inputs.timezone is None:
        return ChecklistItem(
            key="load",
            label="Load profile",
            status="missing",
            detail=(
                "Enter the site's time zone: a typical profile follows the local clock (work "
                "hours, weekends), and without one it would run on UTC."
            ),
        )
    if load.kind == "typical":
        return ChecklistItem(
            key="load",
            label="Load profile",
            # Done, not a warning: an estimate is a valid choice (the result's notes say so).
            status="ok",
            detail=(
                f"Estimated: typical {TYPICAL_LOAD_LABELS[load.load_type]} profile, "
                f"{load.min_kw:g}-{load.max_kw:g} kW, {load.year}. Real data sizes better."
            ),
        )
    return ChecklistItem(
        key="load",
        label="Load profile",
        status="ok",
        detail=f"Entered manually: {len(load.samples)} samples.",
    )


def _history_item(inputs: StudyInputs) -> ChecklistItem:
    label = "History length"
    load = inputs.load
    if load is None:
        return ChecklistItem(
            key="history", label=label, status="missing", detail="Needs a load profile first."
        )
    if load.kind == "typical":
        return ChecklistItem(
            key="history", label=label, status="ok", detail=f"A full year ({load.year}), generated."
        )
    if load.kind == "historian":
        start, end = load.start, load.end
    else:
        times = [sample.time for sample in load.samples]
        start, end = min(times), max(times)
    days = (end - start).total_seconds() / 86400
    if days < SIZING_MIN_HISTORY_DAYS:
        return ChecklistItem(
            key="history",
            label=label,
            status="missing",
            detail=f"{days:.1f} days; at least {SIZING_MIN_HISTORY_DAYS} are needed.",
        )
    if days < SIZING_FULL_YEAR_DAYS:
        return ChecklistItem(
            key="history",
            label=label,
            status="warning",
            detail=(
                f"{days:.0f} days. A full year covers every season and billing month; with "
                "less, the yearly savings are extrapolated."
            ),
        )
    return ChecklistItem(key="history", label=label, status="ok", detail=f"{days:.0f} days.")


def _tariff_item(
    inputs: StudyInputs, tariff: TariffVersion | None, latest_version: int | None
) -> ChecklistItem:
    label = "Tariff"
    if inputs.tariff is None:
        return ChecklistItem(
            key="tariff",
            label=label,
            status="ok",
            detail="None: the run shows no bill or savings. Optional.",
        )
    if tariff is None:
        return ChecklistItem(
            key="tariff",
            label=label,
            status="missing",
            detail="The tariff this study used no longer exists: pick one again.",
        )
    name = f"{tariff.name} (version {tariff.version})"
    if latest_version is not None and latest_version > tariff.version:
        return ChecklistItem(
            key="tariff",
            label=label,
            status="warning",
            detail=f"{name}: version {latest_version} is newer. Switch to it for current rates.",
        )
    if not has_demand_charges(tariff.body):
        return ChecklistItem(
            key="tariff",
            label=label,
            status="warning",
            detail=f"{name} has no demand charge: peak shaving can only change energy cost.",
        )
    return ChecklistItem(key="tariff", label=label, status="ok", detail=name)


def _pv_item(inputs: StudyInputs) -> ChecklistItem:
    pv = inputs.pv
    if pv is None:
        detail = "None: the load profile is read as the site's net grid import. Optional."
    elif pv.kind == "historian":
        detail = f"Historian: {len(pv.components)} point(s) on site {pv.site_id}."
    elif pv.kind == "manual":
        detail = f"Entered: {len(pv.samples)} samples."
    else:
        detail = (
            f"Estimated: {pv.capacity_kwp:g} kWp at {pv.latitude:g}, {pv.longitude:g}, "
            f"{TYPICAL_PV_CLIMATE_LABELS[pv.climate]} weather."
        )
        # Only an entered zone can be checked here (a historian site's is read at the run).
        mismatch = zone_mismatch(pv.longitude, inputs.timezone) if inputs.timezone else None
        if mismatch is not None:
            return ChecklistItem(
                key="pv", label="PV generation", status="warning", detail=f"{detail} {mismatch}"
            )
    return ChecklistItem(key="pv", label="PV generation", status="ok", detail=detail)


def _grid_item(inputs: StudyInputs) -> ChecklistItem:
    grid = inputs.grid
    parts: list[str] = []
    if grid is not None and grid.import_limit_kw is not None:
        parts.append(f"import at most {grid.import_limit_kw:g} kW")
    if grid is not None and grid.export_limit_kw is not None:
        allowed = grid.allowed_pv_curtailment_pct
        waste = f", {allowed:g}% of PV may be wasted" if allowed else ", no PV wasted"
        parts.append(f"export at most {grid.export_limit_kw:g} kW{waste}")
    if not parts:
        return ChecklistItem(
            key="grid",
            label="Grid limits",
            status="ok",
            detail="None: no size can be checked against limits, so none is recommended. Optional.",
        )
    return ChecklistItem(
        key="grid", label="Grid limits", status="ok", detail=_sentence("; ".join(parts))
    )


def _battery_item(inputs: StudyInputs) -> ChecklistItem:
    battery = inputs.battery
    if battery is None or battery.energy_cost_per_kwh is None or battery.power_cost_per_kw is None:
        return ChecklistItem(
            key="battery",
            label="Battery",
            status="ok",
            detail=(
                "Performance entered or default; no costs, so no capex, NPV or payback. "
                "Costs are optional."
            ),
        )
    return ChecklistItem(
        key="battery", label="Battery", status="ok", detail="Performance and costs entered."
    )


def _has_limits(inputs: StudyInputs) -> bool:
    grid = inputs.grid
    return grid is not None and (
        grid.import_limit_kw is not None or grid.export_limit_kw is not None
    )


def _sentence(text: str) -> str:
    """First letter upper case, the rest as written (keeps kW, PV)."""
    return text[:1].upper() + text[1:] + "."
