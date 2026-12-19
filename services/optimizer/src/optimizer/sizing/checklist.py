"""What a study still needs before it can run, and what would make its answer better. Computed
from the inputs alone (no data is read)."""

from optimizer.constants.sizing import SIZING_FULL_YEAR_DAYS, SIZING_MIN_HISTORY_DAYS
from optimizer.schemas.sizing import Checklist, ChecklistItem, StudyInputs


def build_checklist(inputs: StudyInputs) -> Checklist:
    items = [
        _load_item(inputs),
        _history_item(inputs),
        _tariff_item(inputs),
        ChecklistItem(
            key="battery",
            label="Battery cost and performance",
            status="ok" if inputs.battery else "missing",
            detail=(
                "Entered."
                if inputs.battery
                else "Enter the cost per kWh and per kW (installed), efficiency and SOC window."
            ),
        ),
        ChecklistItem(
            key="finance",
            label="Finance assumptions",
            status="ok" if inputs.finance else "missing",
            detail=(
                "Entered."
                if inputs.finance
                else "Enter the project lifetime and discount rate (used for the NPV)."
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
                else "None entered: suggested from the profile's peak (10-40% of it, 1-4 hours)."
            ),
        ),
    ]
    return Checklist(ready=all(item.status != "missing" for item in items), items=items)


def _load_item(inputs: StudyInputs) -> ChecklistItem:
    load = inputs.load
    if load is None:
        return ChecklistItem(
            key="load",
            label="Load profile (grid import)",
            status="missing",
            detail=(
                "Pick the site's grid meter point in the historian (or load points, minus PV), "
                "or enter a profile of time and kW."
            ),
        )
    if load.kind == "historian":
        return ChecklistItem(
            key="load",
            label="Load profile (grid import)",
            status="ok",
            detail=f"Historian: {len(load.components)} point(s) on site {load.site_id}.",
        )
    return ChecklistItem(
        key="load",
        label="Load profile (grid import)",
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


def _tariff_item(inputs: StudyInputs) -> ChecklistItem:
    label = "Tariff (demand charge, energy price)"
    tariff = inputs.tariff
    if tariff is None:
        return ChecklistItem(
            key="tariff",
            label=label,
            status="missing",
            detail="Enter the demand charge per kW per month and the energy price per kWh.",
        )
    if tariff.demand_charge_per_kw_month == 0:
        return ChecklistItem(
            key="tariff",
            label=label,
            status="warning",
            detail="The demand charge is 0: peak shaving then saves nothing.",
        )
    return ChecklistItem(key="tariff", label=label, status="ok", detail="Entered.")
