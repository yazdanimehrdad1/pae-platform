"""The dispatch LP (`lp.py`) written out with one problem's numbers, for the formulation page.

Mirrors `lp._compiled_dispatch_lp` group by group: each described constraint stands for one or
more cvxpy constraint objects (`_Described.groups`), and `described_group_count` must equal the
compiled LP's constraint count (tests check it for every shape), so a change to the LP that isn't
described here fails the tests. Pure: no I/O."""

from dataclasses import dataclass
from typing import Literal

from optimizer.constants.formulation import (
    FORMULATION_INFEASIBILITY_LIMIT,
    FORMULATION_OPTIMALITY_GAP_LIMIT,
)
from optimizer.constants.scheduling import (
    SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH,
    SCHEDULING_CYCLING_TIE_BREAK_PER_KWH,
    SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH,
    SCHEDULING_LP_SOLVER,
    SCHEDULING_SLOT,
    SCHEDULING_SLOT_HOURS,
)
from optimizer.schemas.formulation import (
    ConstraintInstance,
    FormulationConstraint,
    FormulationParameter,
    FormulationTerm,
    FormulationVariable,
    LpBattery,
    LpDemandPeriod,
    LpFormulation,
    LpOptimality,
    LpSlotSeries,
    OptimalityCheck,
    SimultaneousSlot,
)
from optimizer.schemas.scheduling import Schedule, ScheduleProblem, SolveContext, SolverReport
from optimizer.utils.formatting import number


@dataclass(frozen=True)
class _Described:
    constraint: FormulationConstraint
    groups: int  # cvxpy constraint objects it stands for


def _signed(value: float) -> str:
    """`+ 3.2` / `− 3.2`, to continue a sum."""
    return f"− {number(-value)}" if value < 0 else f"+ {number(value)}"


def describe_dispatch_lp(
    problem: ScheduleProblem,
    solution: Schedule,
    report: SolverReport,
    context: SolveContext,
    run: ScheduleProblem,
) -> LpFormulation:
    """`problem` is what the re-plan solved (the forecast load and PV); `run` is the whole run
    with the actual data, shown around it."""
    slots = len(problem.load_kw)
    hours = SCHEDULING_SLOT_HOURS
    names = [battery.asset_id for battery in problem.batteries]
    periods = problem.tariff.demand_periods
    described = _constraints(problem)
    objective = _objective(problem, solution)
    return LpFormulation(
        solve_index=context.solve_index,
        solve_count=context.solve_count,
        solve_start=problem.start,
        resolve_every_minutes=context.resolve_every_minutes,
        slot_hours=hours,
        slot_count=slots,
        timezone=context.timezone,
        solver=SCHEDULING_LP_SOLVER,
        summary=_summary(problem, context),
        objective=objective,
        objective_value=sum(term.value or 0.0 for term in objective),
        parameters=_parameters(problem),
        batteries=[
            LpBattery(
                name=name,
                power_kw=battery.power_kw,
                energy_kwh=battery.energy_kwh,
                min_kwh=battery.min_kwh,
                max_kwh=battery.max_kwh,
                charge_efficiency=battery.charge_efficiency,
                discharge_efficiency=battery.discharge_efficiency,
                initial_soc_kwh=initial,
            )
            for name, battery, initial in zip(
                names, problem.batteries, problem.initial_soc_kwh, strict=True
            )
        ],
        demand_periods=[
            LpDemandPeriod(
                symbol=f"p{index}",
                charge=period.charge_name,
                billing_month=period.billing_month,
                rate_per_kw=period.rate_per_kw_month,
                month_to_date_peak_kw=problem.month_to_date_peaks_kw.get(period.key, 0.0),
                slots=list(period.slot_indices),
            )
            for index, period in enumerate(periods)
        ],
        series=_series(problem),
        run_series=_series(run),
        variables=_variables(problem),
        constraints=[item.constraint for item in described],
        optimality=_optimality(report, names),
        notes=[
            "Energy prices are each period's first tier: tiers depend on the month's total, which "
            "an LP over a 48 h window can't hold (the backtest bills every run in full after).",
            "Load and PV are the forecast this re-plan saw (yesterday's same slot), not what "
            "happened; the state of charge and month-to-date peaks are what really happened up "
            "to here.",
            "The tie-break costs are tiny: they only stop the LP cycling a lossless battery or "
            "curtailing PV when nothing else decides.",
            "The constant − rate × month-to-date peak is left out of the solver's objective (it "
            "doesn't move the optimum); the demand term's value here includes it.",
        ],
    )


def _series(problem: ScheduleProblem) -> LpSlotSeries:
    return LpSlotSeries(
        times=[problem.start + SCHEDULING_SLOT * slot for slot in range(len(problem.load_kw))],
        load_kw=list(problem.load_kw),
        pv_kw=list(problem.pv_kw),
        import_price_per_kwh=list(problem.tariff.import_price_per_kwh),
        export_price_per_kwh=list(problem.tariff.export_price_per_kwh),
    )


def _check(name: str, value: float | None, limit: float, meaning: str) -> OptimalityCheck:
    return OptimalityCheck(
        name=name,
        value=value,
        limit=limit,
        passed=None if value is None else value <= limit,
        meaning=meaning,
    )


def _optimality(report: SolverReport, battery_names: list[str]) -> LpOptimality:
    """The solver's evidence that its answer is the global minimum of this LP."""
    checks = [
        _check(
            "Duality gap",
            report.primal_dual_gap,
            FORMULATION_OPTIMALITY_GAP_LIMIT,
            "Relative difference between the schedule's cost and the dual bound, a lower bound "
            "on every feasible schedule's cost. 0: no schedule costs less.",
        ),
        _check(
            "Primal infeasibility",
            report.max_primal_infeasibility,
            FORMULATION_INFEASIBILITY_LIMIT,
            "The largest amount by which the schedule breaks a constraint (kW or kWh).",
        ),
        _check(
            "Dual infeasibility",
            report.max_dual_infeasibility,
            FORMULATION_INFEASIBILITY_LIMIT,
            "The largest violation of the optimality conditions: how much some move still "
            "allowed by the constraints would lower the cost.",
        ),
    ]
    proven_optimal = report.status == "optimal" and all(check.passed is True for check in checks)
    explanation = [
        "This is a linear program, so it is convex: every local minimum is the global minimum, "
        "and there is no local minimum to get stuck in.",
        "The solver proves it: the dual bound is a lower bound on the cost of every schedule "
        "that meets the constraints, and the schedule found costs the same (duality gap 0).",
        "Several schedules can cost exactly the same: the LP then has many minima, all global. "
        "The tie-break costs choose among them.",
        "Global here means for this horizon and this forecast. Over a month, the rolling "
        "re-plans can still do worse than the best possible month: the backtest's perfect "
        "hindsight run measures that gap.",
    ]
    if report.status != "optimal":
        explanation.append(
            f"The solver ended {report.status}: it met its tolerances only loosely, so the "
            "answer is close to the minimum but not proven."
        )
    if report.simultaneous:
        explanation.append(
            "In some slots a battery charges and discharges at once. The LP has no on/off "
            "variable to forbid it, and here doing so cost no more than anything else (a "
            "negative price, for one, pays to burn energy in the battery's losses). A real "
            "battery can't: settling nets the two, so the site sees the net power, and the "
            "cost of the plan may be a little better than a real battery could do."
        )
    return LpOptimality(
        status=report.status,
        solver=report.solver,
        iterations=report.iterations,
        solver_objective=report.objective,
        proven_optimal=proven_optimal,
        checks=checks,
        relaxation_exact=not report.simultaneous,
        simultaneous=[
            SimultaneousSlot(
                battery=battery_names[use.battery],
                slot=use.slot,
                charge_kw=use.charge_kw,
                discharge_kw=use.discharge_kw,
            )
            for use in report.simultaneous
        ],
        explanation=explanation,
    )


def described_group_count(problem: ScheduleProblem) -> int:
    """How many cvxpy constraint objects the description stands for (tests compare it with the
    compiled LP)."""
    return sum(item.groups for item in _constraints(problem))


def _summary(problem: ScheduleProblem, context: SolveContext) -> list[str]:
    slots = len(problem.load_kw)
    count = len(problem.batteries)
    return [
        f"Re-plan {context.solve_index + 1} of {context.solve_count}: the EMS plans the next "
        f"{slots * SCHEDULING_SLOT_HOURS:g} h ({slots} slots of "
        f"{SCHEDULING_SLOT_HOURS * 60:g} min) "
        f"for {count} batter{'y' if count == 1 else 'ies'}, applies the first "
        f"{context.resolve_every_minutes} min of the plan, then plans again with new readings.",
        "It is a linear program: it chooses grid import and export, battery charge and discharge "
        "and PV curtailment in every slot to minimise what the site pays, while the power balances "
        "in every slot and the batteries stay within their power and charge limits.",
    ]


def _parameters(problem: ScheduleProblem) -> list[FormulationParameter]:
    limits = problem.limits
    parameters = [
        FormulationParameter(
            symbol="Δt", meaning="Slot length", value=SCHEDULING_SLOT_HOURS, unit="h"
        ),
        FormulationParameter(
            symbol="N", meaning="Slots in the horizon", value=len(problem.load_kw), unit="slots"
        ),
        FormulationParameter(
            symbol="import_limit_kw",
            meaning="Import limit (soft: going over costs the penalty)",
            value=limits.import_limit_kw,
            unit="kW",
        ),
        FormulationParameter(
            symbol="export_limit_kw",
            meaning="Export limit (hard: PV is curtailed instead)",
            value=limits.export_limit_kw,
            unit="kW",
        ),
        FormulationParameter(
            symbol="import_limit_penalty",
            meaning="Price of each kWh imported over the limit",
            value=SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH,
            unit="$/kWh",
        ),
        FormulationParameter(
            symbol="curtailment_tie_break",
            meaning="Tiny cost per kWh of PV curtailed",
            value=SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH,
            unit="$/kWh",
        ),
    ]
    if problem.batteries:
        parameters += [
            FormulationParameter(
                symbol="degradation_cost_per_kwh",
                meaning="Wear cost per kWh discharged",
                value=problem.degradation_cost_per_kwh,
                unit="$/kWh",
            ),
            FormulationParameter(
                symbol="terminal_value_per_kwh",
                meaning="Value of each kWh left in the batteries at the end of the horizon",
                value=problem.terminal_energy_value_per_kwh,
                unit="$/kWh",
            ),
            FormulationParameter(
                symbol="cycling_tie_break",
                meaning="Tiny cost per kWh charged or discharged",
                value=SCHEDULING_CYCLING_TIE_BREAK_PER_KWH,
                unit="$/kWh",
            ),
        ]
    return parameters


def _variables(problem: ScheduleProblem) -> list[FormulationVariable]:
    slots = len(problem.load_kw)
    count = len(problem.batteries)
    variables = [
        FormulationVariable(
            symbol="grid_import[t]",
            meaning="Power imported from the grid",
            unit="kW",
            domain="≥ 0",
            count=slots,
        ),
        FormulationVariable(
            symbol="grid_export[t]",
            meaning="Power exported to the grid",
            unit="kW",
            domain="≥ 0",
            count=slots,
        ),
        FormulationVariable(
            symbol="curtailed[t]", meaning="PV not used", unit="kW", domain="≥ 0", count=slots
        ),
        FormulationVariable(
            symbol="import_excess[t]",
            meaning="Import above the import limit",
            unit="kW",
            domain="≥ 0",
            count=slots,
        ),
    ]
    if count:
        variables += [
            FormulationVariable(
                symbol="charge[b,t]",
                meaning="Battery charging power (grid side)",
                unit="kW",
                domain="≥ 0",
                count=count * slots,
            ),
            FormulationVariable(
                symbol="discharge[b,t]",
                meaning="Battery discharging power (grid side)",
                unit="kW",
                domain="≥ 0",
                count=count * slots,
            ),
            FormulationVariable(
                symbol="soc[b,t]",
                meaning="Energy stored at the start of slot t (t = N: the end of the horizon)",
                unit="kWh",
                domain="free (bounded by constraints)",
                count=count * (slots + 1),
            ),
        ]
    if problem.tariff.demand_periods:
        variables.append(
            FormulationVariable(
                symbol="peak[p]",
                meaning="The demand period's peak import this month, after the horizon",
                unit="kW",
                domain="free (bounded by constraints)",
                count=len(problem.tariff.demand_periods),
            )
        )
    return variables


def _objective(problem: ScheduleProblem, solution: Schedule) -> list[FormulationTerm]:
    hours = SCHEDULING_SLOT_HOURS
    tariff = problem.tariff
    first_import, first_export = tariff.import_price_per_kwh[0], tariff.export_price_per_kwh[0]
    slots = len(problem.load_kw)
    cost = solution.cost
    terms = [
        FormulationTerm(
            name="Energy",
            expression="Δt · Σ_t ( import_price[t] · grid_import[t] − export_price[t] · "
            "grid_export[t] )",
            with_values=f"{number(hours)} · ( {number(first_import)} · grid_import[0] − "
            f"{number(first_export)} · grid_export[0] + … over {slots} slots )",
            description="What the imported energy costs minus what the exported energy earns, at "
            "each slot's price. This is what makes the battery shift energy from cheap to "
            "expensive hours and use PV on site when export earns less than import costs.",
            value=cost.import_energy - cost.export_revenue,
            unit="$",
        ),
    ]
    if tariff.demand_periods:
        rates = " ".join(
            f"{_signed(period.rate_per_kw_month)} · peak[p{index}]"
            for index, period in enumerate(tariff.demand_periods)
        ).removeprefix("+ ")
        peaks = solution.demand_peaks_kw
        terms.append(
            FormulationTerm(
                name="Demand charges",
                expression="Σ_p rate_per_kw[p] · peak[p]",
                with_values=rates,
                description="Each demand charge's rate times the month's peak import in its "
                "hours. The peak already set this month is a floor (a constraint below), so the "
                "plan only pays for raising it: this is what makes the battery shave peaks.",
                value=sum(
                    period.rate_per_kw_month * peaks.get(period.key, 0.0)
                    for period in tariff.demand_periods
                ),
                unit="$",
            )
        )
    curtailed_kwh = hours * sum(solution.pv_curtailed_kw)
    excess_kwh = hours * sum(solution.import_limit_excess_kw)
    terms.append(
        FormulationTerm(
            name="Import over the limit",
            expression="import_limit_penalty · Δt · Σ_t import_excess[t]",
            with_values=f"{number(SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH)} · {number(hours)} · "
            "Σ_t import_excess[t]",
            description="A heavy price on every kWh imported above the import limit: the load "
            "must still be served, so the limit is soft, but the plan avoids going over whenever "
            "the battery can. Zero without a limit.",
            value=SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH * excess_kwh,
            unit="$",
        )
    )
    terms.append(
        FormulationTerm(
            name="Curtailment tie-break",
            expression="curtailment_tie_break · Δt · Σ_t curtailed[t]",
            with_values=f"{number(SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH)} · {number(hours)} · "
            "Σ_t curtailed[t]",
            description="A tiny cost so PV is only thrown away when it must be (export limit).",
            value=SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH * curtailed_kwh,
            unit="$",
        )
    )
    if problem.batteries:
        moved_kwh = hours * sum(abs(value) for series in solution.battery_kw for value in series)
        terms += [
            FormulationTerm(
                name="Degradation",
                expression="degradation_cost_per_kwh · Δt · Σ_b Σ_t discharge[b,t]",
                with_values=f"{number(problem.degradation_cost_per_kwh)} · {number(hours)} · "
                "Σ_b Σ_t discharge[b,t]",
                description="The battery's wear per kWh discharged, so it only cycles when the "
                "saving is worth more. Zero when no degradation cost is given.",
                value=cost.degradation,
                unit="$",
            ),
            FormulationTerm(
                name="Cycling tie-break",
                expression="cycling_tie_break · Δt · Σ_b Σ_t ( charge[b,t] + discharge[b,t] )",
                with_values=f"{number(SCHEDULING_CYCLING_TIE_BREAK_PER_KWH)} · {number(hours)} · "
                "Σ_b Σ_t ( charge[b,t] + discharge[b,t] )",
                description="A tiny cost so a battery doesn't charge and discharge for nothing.",
                value=SCHEDULING_CYCLING_TIE_BREAK_PER_KWH * moved_kwh,
                unit="$",
            ),
            FormulationTerm(
                name="Energy left at the end",
                expression="− terminal_value_per_kwh · Σ_b soc[b,N]",
                with_values=f"− {number(problem.terminal_energy_value_per_kwh)} · Σ_b "
                f"soc[b,{slots}]",
                description="A credit for the energy still stored when the horizon ends, so the "
                "plan doesn't empty the batteries just because its window stops there.",
                value=-cost.terminal_energy_credit,
                unit="$",
            ),
        ]
    return terms


def _constraints(problem: ScheduleProblem) -> list[_Described]:
    """In the order `lp._compiled_dispatch_lp` adds them."""
    slots = range(len(problem.load_kw))
    hours = number(SCHEDULING_SLOT_HOURS)
    batteries = problem.batteries
    names = [battery.asset_id for battery in batteries]
    limits = problem.limits
    load, pv = problem.load_kw, problem.pv_kw
    items = [
        _Described(
            FormulationConstraint(
                name="PV curtailment",
                expression="curtailed[t] ≤ pv[t]   ∀ t",
                scope="each slot",
                description="Only PV that is there can be curtailed.",
                instances=[
                    ConstraintInstance(
                        slot=slot, battery=None, text=f"curtailed[{slot}] ≤ {number(pv[slot])}"
                    )
                    for slot in slots
                ],
            ),
            1,
        )
    ]
    if batteries:
        items += [
            _Described(
                FormulationConstraint(
                    name="Starting charge",
                    expression="soc[b,0] = initial_soc_kwh[b]   ∀ b",
                    scope="each battery",
                    description="Each battery starts the horizon at its measured state of charge.",
                    instances=[
                        ConstraintInstance(
                            slot=None, battery=name, text=f"soc[{index},0] = {number(initial)}"
                        )
                        for index, (name, initial) in enumerate(
                            zip(names, problem.initial_soc_kwh, strict=True)
                        )
                    ],
                ),
                1,
            ),
            _Described(
                FormulationConstraint(
                    name="Energy balance of the battery",
                    expression="soc[b,t+1] = soc[b,t] + Δt · ( charge_efficiency[b] · "
                    "charge[b,t] − discharge_loss[b] · discharge[b,t] )   ∀ b, t",
                    scope="each battery and slot",
                    description="Charging stores less than it draws (charge efficiency) and "
                    "discharging takes more than it delivers (discharge_loss = 1 / discharge "
                    "efficiency): the round-trip losses.",
                    instances=[
                        ConstraintInstance(
                            slot=slot,
                            battery=names[index],
                            text=f"soc[{index},{slot + 1}] = soc[{index},{slot}] + {hours} · ( "
                            f"{number(battery.charge_efficiency)} · charge[{index},{slot}] − "
                            f"{number(1 / battery.discharge_efficiency)} · "
                            f"discharge[{index},{slot}] )",
                        )
                        for index, battery in enumerate(batteries)
                        for slot in slots
                    ],
                ),
                1,
            ),
            _Described(
                FormulationConstraint(
                    name="Minimum charge",
                    expression="soc[b,t] ≥ min_kwh[b]   ∀ b, t = 0…N",
                    scope="each battery and slot",
                    description="The state of charge never goes below the battery's minimum SOC.",
                    instances=_soc_bounds(problem, "≥"),
                ),
                1,
            ),
            _Described(
                FormulationConstraint(
                    name="Maximum charge",
                    expression="soc[b,t] ≤ max_kwh[b]   ∀ b, t = 0…N",
                    scope="each battery and slot",
                    description="The state of charge never goes above the battery's maximum SOC.",
                    instances=_soc_bounds(problem, "≤"),
                ),
                1,
            ),
            _Described(
                FormulationConstraint(
                    name="Battery power",
                    expression="charge[b,t] + discharge[b,t] ≤ power_kw[b]   ∀ b, t",
                    scope="each battery and slot",
                    description="Charge and discharge together stay within the inverter's power "
                    "(the optimum never does both at once: it would only lose energy).",
                    instances=[
                        ConstraintInstance(
                            slot=slot,
                            battery=names[index],
                            text=f"charge[{index},{slot}] + discharge[{index},{slot}] ≤ "
                            f"{number(battery.power_kw)}",
                        )
                        for index, battery in enumerate(batteries)
                        for slot in slots
                    ],
                ),
                1,
            ),
        ]

    battery_sum = " − Σ_b ( discharge[b,t] − charge[b,t] )" if batteries else ""
    items.append(
        _Described(
            FormulationConstraint(
                name="Power balance at the grid connection",
                expression="grid_import[t] − grid_export[t] = load[t] − ( pv[t] − curtailed[t] )"
                f"{battery_sum}   ∀ t",
                scope="each slot",
                description="What the grid supplies is the load, minus the PV used, minus what "
                "the batteries deliver (charging adds to it).",
                instances=[
                    ConstraintInstance(
                        slot=slot,
                        battery=None,
                        text=f"grid_import[{slot}] − grid_export[{slot}] = {number(load[slot])} − "
                        f"( {number(pv[slot])} − curtailed[{slot}] )"
                        + "".join(
                            f" − ( discharge[{index},{slot}] − charge[{index},{slot}] )"
                            for index in range(len(batteries))
                        ),
                    )
                    for slot in slots
                ],
            ),
            1,
        )
    )
    if limits.import_limit_kw is not None:
        limit = number(limits.import_limit_kw)
        items.append(
            _Described(
                FormulationConstraint(
                    name="Import limit (soft)",
                    expression="grid_import[t] ≤ import_limit_kw + import_excess[t]   ∀ t",
                    scope="each slot",
                    description="Import may go over the limit only through import_excess, which "
                    "the objective prices heavily.",
                    instances=[
                        ConstraintInstance(
                            slot=slot,
                            battery=None,
                            text=f"grid_import[{slot}] ≤ {limit} + import_excess[{slot}]",
                        )
                        for slot in slots
                    ],
                ),
                1,
            )
        )
    else:
        items.append(
            _Described(
                FormulationConstraint(
                    name="No import limit",
                    expression="import_excess[t] = 0   ∀ t",
                    scope="each slot",
                    description="Without an import limit there is nothing to exceed.",
                    instances=[
                        ConstraintInstance(
                            slot=slot, battery=None, text=f"import_excess[{slot}] = 0"
                        )
                        for slot in slots
                    ],
                ),
                1,
            )
        )
    if limits.export_limit_kw is not None:
        limit = number(limits.export_limit_kw)
        items.append(
            _Described(
                FormulationConstraint(
                    name="Export limit (hard)",
                    expression="grid_export[t] ≤ export_limit_kw   ∀ t",
                    scope="each slot",
                    description="Export never exceeds the limit: surplus PV is stored or "
                    "curtailed.",
                    instances=[
                        ConstraintInstance(
                            slot=slot, battery=None, text=f"grid_export[{slot}] ≤ {limit}"
                        )
                        for slot in slots
                    ],
                ),
                1,
            )
        )

    periods = problem.tariff.demand_periods
    if periods:
        items += [
            _Described(
                FormulationConstraint(
                    name="Demand peak: this month so far",
                    expression="peak[p] ≥ month_to_date_peak_kw[p]   ∀ p",
                    scope="each demand period",
                    description="The month's peak can't be lower than the peak already set this "
                    "month before the horizon.",
                    instances=[
                        ConstraintInstance(
                            slot=None,
                            battery=None,
                            text=f"peak[p{index}] ≥ "
                            f"{number(problem.month_to_date_peaks_kw.get(period.key, 0.0))}   "
                            f"({period.charge_name}, {period.billing_month})",
                        )
                        for index, period in enumerate(periods)
                    ],
                ),
                1,
            ),
            _Described(
                FormulationConstraint(
                    name="Demand peak: every import in its hours",
                    expression="peak[p] ≥ slot_mask[p,t] · grid_import[t]   ∀ p, t   "
                    "(slot_mask[p,t] = 1 in the period's hours, else 0)",
                    scope="each demand period and slot",
                    description="The peak is at least every import in the period's hours, so "
                    "minimising rate × peak pushes the highest import down. Shown: the slots "
                    "where the mask is 1 (the others read peak[p] ≥ 0).",
                    instances=[
                        ConstraintInstance(
                            slot=slot,
                            battery=None,
                            text=f"peak[p{index}] ≥ grid_import[{slot}]",
                        )
                        for index, period in enumerate(periods)
                        for slot in period.slot_indices
                    ],
                ),
                len(periods),
            ),
        ]
    return items


def _soc_bounds(problem: ScheduleProblem, sign: Literal["≥", "≤"]) -> list[ConstraintInstance]:
    """soc ≥ min / soc ≤ max for every battery at every point t = 0…N (slot N is the end)."""
    points = range(len(problem.load_kw) + 1)
    return [
        ConstraintInstance(
            slot=point,
            battery=battery.asset_id,
            text=f"soc[{index},{point}] {sign} "
            f"{number(battery.min_kwh if sign == '≥' else battery.max_kwh)}",
        )
        for index, battery in enumerate(problem.batteries)
        for point in points
    ]
