"""A sizing run's problem written out for the formulation page, from the study and its result.

Sizing is not a solver problem: it tries each (power, energy) pair, simulates the year slot by
slot with the dispatch rules of `dispatch.py` (perfect knowledge), and picks a size from the
outcomes (`run._pick`). So the page shows the decision set, the dispatch rules as the
'constraints' every slot follows (with the featured size's numbers) and the selection rule as
the 'objective'. Mirrors `dispatch.py` and `run.py`; change them together. Pure."""

from typing import Literal

from optimizer.constants.sizing import (
    SIZING_PEAK_TARGET_SEARCH_STEPS,
    SIZING_PEAK_TARGET_TOLERANCE_KW,
    SIZING_RESERVE_LOOKAHEAD_SLOTS,
    SIZING_SLOT_HOURS,
)
from optimizer.schemas.formulation import (
    ConstraintInstance,
    FeaturedSize,
    FormulationConstraint,
    FormulationParameter,
    SizingCandidateRow,
    SizingFormulation,
    SizingSelectionStep,
)
from optimizer.schemas.sizing import BatteryAssumptions, CandidateResult, SizingResult, Study
from optimizer.schemas.tariffs import TariffBody
from optimizer.sizing.dispatch import DispatchRule
from optimizer.sizing.outcome import has_limits
from optimizer.sizing.run import dispatch_rule
from optimizer.utils.exceptions import StudyNotReadyError
from optimizer.utils.formatting import number

SizingMode = Literal["shave_peaks", "hold_limit", "hold_limit_pv_first", "self_consumption"]

_MODE_SUMMARY: dict[SizingMode, str] = {
    "shave_peaks": "Each month the battery holds grid import at the lowest level it can "
    "(the month's target), discharging above it and recharging below it.",
    "hold_limit": "The battery discharges only to hold import at or below the import limit; "
    "it doesn't also cycle for self-consumption.",
    "hold_limit_pv_first": "The battery keeps the charge it needs to hold import at or below the "
    "limit over the next 24 hours, and uses the rest for PV: it stores surplus and covers the "
    "load with it.",
    "self_consumption": "No import limit or demand charge: the battery stores PV surplus and "
    "covers the load with it, and never charges from the grid.",
}


def mode_of(rule: DispatchRule) -> SizingMode:
    if rule.self_consumption:
        return "self_consumption"
    if rule.import_limit_kw is not None and not rule.shave_peaks:
        return "hold_limit_pv_first" if rule.pv_first else "hold_limit"
    return "shave_peaks"


def describe_sizing(study: Study, body: TariffBody | None) -> SizingFormulation:
    result = study.result
    if result is None:
        raise StudyNotReadyError("run the study first: its formulation is built from the run")
    inputs = study.inputs
    rule = dispatch_rule(result.limits, body, inputs.pv is not None)
    mode = mode_of(rule)
    # A run without battery assumptions uses the defaults (`SizingService.run`).
    battery = inputs.battery or BatteryAssumptions()
    size = _featured_size(result.candidates[result.featured_index], battery)
    return SizingFormulation(
        study_id=study.id,
        study_name=study.name,
        ran_at=result.ran_at,
        timezone=result.timezone,
        slot_hours=SIZING_SLOT_HOURS,
        slot_count=result.data_quality.slots,
        mode=mode,
        summary=[
            f"Sizing tries {len(result.candidates)} battery sizes. For each it simulates the "
            f"{result.data_quality.days:g} days of data slot by slot ({SIZING_SLOT_HOURS * 60:g} "
            "min) with fixed dispatch rules, knowing the whole year in advance, then picks a size "
            "from the outcomes. There is no solver: the 'constraints' below are the rules every "
            "slot follows, and the 'objective' is the selection rule.",
            _MODE_SUMMARY[mode],
        ],
        decision=_decision(result),
        candidate_basis=_basis(result),
        candidates=[
            SizingCandidateRow(
                index=index,
                power_kw=candidate.power_kw,
                energy_kwh=candidate.energy_kwh,
                meets_limits=candidate.outcome.meets_limits,
                capex=candidate.capex,
                npv=candidate.npv,
                self_consumption_pct=candidate.outcome.self_consumption_pct,
                average_peak_reduction_kw=candidate.average_peak_reduction_kw,
            )
            for index, candidate in enumerate(result.candidates)
        ],
        selection=_selection(result),
        selected_index=result.featured_index,
        parameters=_parameters(result, size),
        constraints=_rules(rule, mode, size, inputs.pv is not None),
        notes=[
            "Perfect knowledge: the targets and reserves are set from the actual year, so this "
            "is an upper bound on what a real controller achieves (the Run optimization page "
            "replays a size with a forecast).",
            "The battery starts the year full; the charge carries over between months.",
            "The bill and savings come from the tariff library's bill on each size's grid "
            "profile (tiers, fixed and minimum charges included).",
        ],
    )


def _decision(result: SizingResult) -> str:
    powers = sorted({candidate.power_kw for candidate in result.candidates})
    energies = sorted({candidate.energy_kwh for candidate in result.candidates})
    pairs = len(result.candidates)
    grid = len(powers) * len(energies) == pairs
    power_set = ", ".join(number(power) for power in powers)
    energy_set = ", ".join(number(energy) for energy in energies)
    if grid:
        return f"(P, E) ∈ {{{power_set}}} kW × {{{energy_set}}} kWh   ({pairs} sizes)"
    listed = ", ".join(
        f"({number(item.power_kw)}, {number(item.energy_kwh)})" for item in result.candidates
    )
    return f"(P kW, E kWh) ∈ {{{listed}}}"


def _basis(result: SizingResult) -> str:
    basis = result.candidate_basis
    if basis.source == "entered":
        return "Entered in the study: every power with every energy."
    if basis.source == "limits" and result.need is not None:
        powers = ", ".join(f"{factor:g}" for factor in basis.power_factors)
        energies = ", ".join(f"{factor:g}" for factor in basis.energy_factors)
        return (
            f"Suggested from what the limits need ({number(result.need.power_kw)} kW, "
            f"{number(result.need.energy_kwh)} kWh): power × {{{powers}}}, energy × {{{energies}}}."
        )
    fractions = ", ".join(f"{fraction:g}" for fraction in basis.peak_fractions)
    durations = ", ".join(f"{hours:g}" for hours in basis.durations_h)
    return (
        f"Suggested from the peak ({number(result.baseline.peak_import_kw)} kW): power = peak × "
        f"{{{fractions}}}, energy = power × {{{durations}}} h."
    )


def _selection(result: SizingResult) -> list[SizingSelectionStep]:
    candidates = result.candidates
    limits_given = has_limits(result.limits)
    meeting = [index for index, item in enumerate(candidates) if item.outcome.meets_limits]
    steps = [
        SizingSelectionStep(
            rule="Keep the sizes that meet the limits: import over the limit = 0 and PV wasted "
            "within the allowed share, every slot of the year.",
            applies=limits_given,
            detail=(
                f"{len(meeting)} of {len(candidates)} sizes meet them"
                + (f": #{', #'.join(str(index) for index in meeting)}." if meeting else ".")
                if limits_given
                else "No limit given: every size is kept."
            ),
        ),
        SizingSelectionStep(
            rule="Recommend among those: minimise capex when the costs are known, else the "
            "smallest size (kWh, then kW).",
            applies=result.recommended_index is not None,
            detail=(
                f"#{result.recommended_index}, by "
                + ("lowest capex." if result.recommended_by == "capex" else "smallest size.")
                if result.recommended_index is not None
                else "Nothing recommended (no limits, or no size meets them)."
            ),
        ),
        SizingSelectionStep(
            rule="Best NPV: maximise NPV over all sizes (needs costs and a tariff).",
            applies=result.best_npv_index is not None,
            detail=(
                f"#{result.best_npv_index}."
                if result.best_npv_index is not None
                else "No money results (costs or tariff missing)."
            ),
        ),
        SizingSelectionStep(
            rule="Featured size: the recommended one, else the best NPV, else the most useful "
            "(highest self-consumption with PV, else the largest average peak reduction).",
            applies=True,
            detail=f"#{result.featured_index}.",
        ),
    ]
    return steps


def _featured_size(candidate: CandidateResult, battery: BatteryAssumptions) -> FeaturedSize:
    return FeaturedSize(
        power_kw=candidate.power_kw,
        energy_kwh=candidate.energy_kwh,
        min_kwh=candidate.energy_kwh * battery.min_soc_pct / 100,
        max_kwh=candidate.energy_kwh * battery.max_soc_pct / 100,
        round_trip=battery.round_trip_efficiency_pct / 100,
    )


def _parameters(result: SizingResult, size: FeaturedSize) -> list[FormulationParameter]:
    limits = result.limits
    return [
        FormulationParameter(symbol="Δt", meaning="Slot length", value=SIZING_SLOT_HOURS, unit="h"),
        FormulationParameter(
            symbol="N", meaning="Slots in the data", value=result.data_quality.slots, unit="slots"
        ),
        FormulationParameter(
            symbol="import_limit_kw",
            meaning="Import limit",
            value=None if limits is None else limits.import_limit_kw,
            unit="kW",
        ),
        FormulationParameter(
            symbol="export_limit_kw",
            meaning="Export limit (PV above it is stored or wasted)",
            value=None if limits is None else limits.export_limit_kw,
            unit="kW",
        ),
        FormulationParameter(
            symbol="η_rt", meaning="Round-trip efficiency", value=size.round_trip, unit=""
        ),
        FormulationParameter(
            symbol="η",
            meaning="One-way efficiency (√η_rt, charging and discharging alike)",
            value=size.one_way,
            unit="",
        ),
        FormulationParameter(
            symbol="P", meaning="Featured size: power", value=size.power_kw, unit="kW"
        ),
        FormulationParameter(
            symbol="E", meaning="Featured size: energy", value=size.energy_kwh, unit="kWh"
        ),
        FormulationParameter(
            symbol="min_kwh", meaning="Lowest charge (E × min SOC)", value=size.min_kwh, unit="kWh"
        ),
        FormulationParameter(
            symbol="max_kwh",
            meaning="Highest charge (E × max SOC)",
            value=size.max_kwh,
            unit="kWh",
        ),
        FormulationParameter(
            symbol="lookahead",
            meaning="Reserve look-ahead (PV first)",
            value=SIZING_RESERVE_LOOKAHEAD_SLOTS * SIZING_SLOT_HOURS,
            unit="h",
        ),
        FormulationParameter(
            symbol="search_steps",
            meaning="Bisection steps for each month's target",
            value=SIZING_PEAK_TARGET_SEARCH_STEPS,
            unit="",
        ),
        FormulationParameter(
            symbol="tolerance",
            meaning="How far over the target still counts as held",
            value=SIZING_PEAK_TARGET_TOLERANCE_KW,
            unit="kW",
        ),
    ]


def _rule_text(
    name: str, expression: str, with_values: str, description: str, scope: str = "each slot"
) -> FormulationConstraint:
    return FormulationConstraint(
        name=name,
        expression=expression,
        scope=scope,
        description=description,
        instances=[ConstraintInstance(slot=None, battery=None, text=with_values)],
    )


def _rules(
    rule: DispatchRule, mode: SizingMode, size: FeaturedSize, has_pv: bool
) -> list[FormulationConstraint]:
    """`dispatch.py`'s rules in the order a slot applies them, with the featured size's numbers."""
    hours = number(SIZING_SLOT_HOURS)
    power, low, high, one_way = (
        number(size.power_kw),
        number(size.min_kwh),
        number(size.max_kwh),
        number(size.one_way),
    )
    rules = [
        _rule_text(
            "Net load",
            "net[t] = load[t] − pv[t]" if has_pv else "net[t] = load[t]",
            "net[t] = load[t] − pv[t]" if has_pv else "net[t] = load[t]",
            "What the site would import (positive) or export (negative) with no battery.",
        ),
        _rule_text(
            "Starting charge",
            "soc[0] = max_kwh",
            f"soc[0] = {high}",
            "The battery starts the year full; the charge carries over between months.",
            scope="once",
        ),
        _rule_text(
            "Charge window",
            "min_kwh ≤ soc[t] ≤ max_kwh",
            f"{low} ≤ soc[t] ≤ {high}",
            "Every rule below caps its kW so the charge stays inside the SOC window.",
        ),
        _rule_text(
            "Battery power",
            "0 ≤ discharge[t] ≤ P,   0 ≤ charge[t] ≤ P",
            f"0 ≤ discharge[t] ≤ {power},   0 ≤ charge[t] ≤ {power}",
            "A slot either discharges or charges, never both.",
        ),
        _rule_text(
            "Energy balance of the battery",
            "soc[t+1] = soc[t] + Δt · η · charge[t] − Δt · discharge[t] / η",
            f"soc[t+1] = soc[t] + {hours} · {one_way} · charge[t] − {hours} · discharge[t] / "
            f"{one_way}",
            "Losses on the way in and on the way out (η = √ round-trip efficiency).",
        ),
        _target_rule(rule, mode, size),
        _rule_text(
            "1. Discharge above the target",
            "if net[t] > target[m]:  discharge[t] = min( net[t] − target[m], P, "
            "(soc[t] − min_kwh) · η / Δt )",
            f"if net[t] > target[m]:  discharge[t] = min( net[t] − target[m], {power}, "
            f"(soc[t] − {low}) · {one_way} / {hours} )",
            "Import above the month's target is discharged away, as far as power and charge allow.",
        ),
    ]
    if rule.pv_first:
        rules += [
            _rule_text(
                "Reserve for the next 24 hours",
                "reserve[t] = min_kwh + min( Σ_{k=t+1…t+lookahead} max(0, net[k] − target[m]) · "
                "Δt / η,  max_kwh − min_kwh )",
                f"reserve[t] = {low} + min( Σ_{{k=t+1…t+{SIZING_RESERVE_LOOKAHEAD_SLOTS}}} "
                f"max(0, net[k] − target[m]) · {hours} / {one_way},  "
                f"{number(size.max_kwh - size.min_kwh)} )",
                "The charge the import over the target needs in the next 24 hours: kept back "
                "for that, the rest is for PV.",
            ),
            _rule_text(
                "2. Cover the load from charge above the reserve",
                "else if net[t] > 0 and soc[t] > reserve[t]:  discharge[t] = min( net[t], P, "
                "(soc[t] − reserve[t]) · η / Δt )",
                f"else if net[t] > 0 and soc[t] > reserve[t]:  discharge[t] = min( net[t], "
                f"{power}, (soc[t] − reserve[t]) · {one_way} / {hours} )",
                "Stored PV covers the load, down to the reserve.",
            ),
        ]
    export_limit = rule.export_limit_kw
    if export_limit is not None:
        rules.append(
            _rule_text(
                "Room for later PV",
                "ceiling[t] = max_kwh − min( room[t] · η,  max_kwh − min_kwh ),   room[t] = PV "
                "over the export limit later the same local day (kWh)",
                f"ceiling[t] = {high} − min( room[t] · {one_way},  "
                f"{number(size.max_kwh - size.min_kwh)} )",
                "Charging from other sources stops at the ceiling, so the battery can still take "
                "the PV that would otherwise be wasted later that day.",
            )
        )
    grid_level = "reserve[t]" if rule.pv_first else "ceiling[t]" if export_limit else "max_kwh"
    rules.append(
        _rule_text(
            "3. Otherwise charge",
            "charge[t] = overflow[t] + pv_surplus[t] + from_grid[t]  ≤  min( P, (max_kwh − "
            "soc[t]) / (η · Δt) )",
            f"charge[t] = overflow[t] + pv_surplus[t] + from_grid[t]  ≤  min( {power}, "
            f"({high} − soc[t]) / ({one_way} · {hours}) )",
            "In this order: PV over the export limit (always stored); other PV surplus up to "
            "the ceiling; "
            + (
                "never from the grid."
                if mode == "self_consumption"
                else f"the grid only while net[t] is below the target, up to {grid_level}."
            ),
        )
    )
    if export_limit is not None:
        rules.append(
            _rule_text(
                "4. Wasted PV",
                "curtailed[t] = max( 0, −(net[t] − battery[t]) − export_limit_kw )",
                f"curtailed[t] = max( 0, −(net[t] − battery[t]) − {number(export_limit)} )",
                "What the battery couldn't take and the export limit doesn't allow is curtailed.",
            )
        )
    return rules


def _target_rule(rule: DispatchRule, mode: SizingMode, size: FeaturedSize) -> FormulationConstraint:
    if mode == "self_consumption":
        return _rule_text(
            "Month target",
            "target[m] = 0",
            "target[m] = 0",
            "No limit or demand charge: any import is worth covering from stored PV.",
            scope="each billing month",
        )
    limit = rule.import_limit_kw
    if mode in ("hold_limit", "hold_limit_pv_first") and limit is not None:
        return _rule_text(
            "Month target",
            "target[m] = import_limit_kw",
            f"target[m] = {number(limit)}",
            "The target is the import limit itself.",
            scope="each billing month",
        )
    capped = "" if limit is None else ", import_limit_kw"
    capped_value = "" if limit is None else f", {number(limit)}"
    return _rule_text(
        "Month target",
        "target[m] = min( lowest T ∈ [max(peak[m] − P, 0), peak[m]] that the rules hold "
        f"(net[t] − battery[t] ≤ T + tolerance ∀ t ∈ m){capped} )",
        f"target[m] = min( lowest T ∈ [max(peak[m] − {number(size.power_kw)}, 0), peak[m]] found "
        f"by bisection in {SIZING_PEAK_TARGET_SEARCH_STEPS} steps{capped_value} )",
        "Each month the lowest import level the battery can hold, found by simulating the month "
        "at trial targets (demand charges, or no other goal).",
        scope="each billing month",
    )
