"""C0: the rule-based policy, the baseline every optimizer step must beat. Slot by slot, in order:

1. PV surplus charges the batteries (self-consumption); the rest is exported, and PV above the
   export limit is curtailed.
2. Import above the slot's peak target (or the import limit) is discharged away. A demand
   period's target is the month-to-date peak, or the forecast peak minus the batteries' total
   power when that is higher (a target the batteries can't reach would empty them early).
3. In expensive slots (top price quartile of the horizon, so every slot when the price is flat)
   the batteries cover the load: arbitrage and evening self-consumption.
4. In cheap slots (bottom quartile, only when prices differ) they charge from the grid, staying
   under the peak target and the import limit.

It never discharges to export and has no look-ahead beyond the targets: that is the LP's job.
"""

from collections.abc import Sequence

from optimizer.constants.scheduling import (
    SCHEDULING_RULE_CHEAP_PRICE_QUANTILE,
    SCHEDULING_RULE_EXPENSIVE_PRICE_QUANTILE,
)
from optimizer.scheduling.plant import deliverable_kw
from optimizer.scheduling.settle import settle, soc_after
from optimizer.schemas.scheduling import BatteryUnit, Schedule, ScheduleProblem

POLICY_NAME = "rule_based"


def price_quantile(prices: Sequence[float], fraction: float) -> float:
    """The nearest-rank quantile of the prices."""
    ordered = sorted(prices)
    return ordered[min(int(fraction * len(ordered)), len(ordered) - 1)]


def slot_peak_targets(problem: ScheduleProblem) -> list[float | None]:
    """Per slot, the lowest peak target of the demand periods covering it (None: no demand
    charge applies)."""
    total_power = sum(battery.power_kw for battery in problem.batteries)
    net = [load - pv for load, pv in zip(problem.load_kw, problem.pv_kw, strict=True)]
    targets: list[float | None] = [None] * len(net)
    for period in problem.tariff.demand_periods:
        before = problem.month_to_date_peaks_kw.get(period.key, 0.0)
        reachable = max(net[index] for index in period.slot_indices) - total_power
        target = max(before, reachable, 0.0)
        for index in period.slot_indices:
            current = targets[index]
            targets[index] = target if current is None else min(current, target)
    return targets


def split_request(
    batteries: Sequence[BatteryUnit], soc_kwh: Sequence[float], requested_kw: float
) -> list[float]:
    """Share a site-level request (+ discharge / - charge) among the batteries in order, each
    taking what its power and state of charge allow."""
    remaining = requested_kw
    shares: list[float] = []
    for battery, soc in zip(batteries, soc_kwh, strict=True):
        share = deliverable_kw(battery, soc, remaining)
        shares.append(share)
        remaining -= share
    return shares


def rule_based(problem: ScheduleProblem) -> Schedule:
    prices = problem.tariff.import_price_per_kwh
    cheap = price_quantile(prices, SCHEDULING_RULE_CHEAP_PRICE_QUANTILE)
    expensive = price_quantile(prices, SCHEDULING_RULE_EXPENSIVE_PRICE_QUANTILE)
    arbitrage = cheap < expensive
    targets = slot_peak_targets(problem)
    import_limit = problem.limits.import_limit_kw
    export_limit = problem.limits.export_limit_kw
    total_power = sum(battery.power_kw for battery in problem.batteries)

    soc = list(problem.initial_soc_kwh)
    battery_kw: list[list[float]] = [[] for _ in problem.batteries]
    curtailed: list[float] = []
    for index, (load, pv) in enumerate(zip(problem.load_kw, problem.pv_kw, strict=True)):
        net = load - pv
        target = targets[index]
        request = 0.0
        if net < 0:
            request = net  # charge from the surplus
        else:
            caps = [cap for cap in (target, import_limit) if cap is not None]
            request = max([0.0, *(net - cap for cap in caps)])
            if prices[index] >= expensive:
                request = net
            elif arbitrage and prices[index] <= cheap and request == 0:
                headroom = min([total_power, *(cap - net for cap in caps)])
                request = -max(headroom, 0.0)
        shares = split_request(problem.batteries, soc, request)
        for position, (battery, share) in enumerate(zip(problem.batteries, shares, strict=True)):
            battery_kw[position].append(share)
            soc[position] = soc_after(battery, soc[position], share)
        export = pv + sum(shares) - load
        over_limit = 0.0 if export_limit is None else export - export_limit
        curtailed.append(min(max(over_limit, 0.0), pv))
    return settle(problem, POLICY_NAME, battery_kw, curtailed)
