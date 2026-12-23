"""EMS scheduling: the dispatch engine's resolution, horizons, solver and policy tuning."""

from datetime import timedelta

# The schedule resolution: forecasts, prices and setpoints are all on 15-minute slots
# (demand charges bill 15-minute means).
SCHEDULING_SLOT = timedelta(minutes=15)
SCHEDULING_SLOT_HOURS = SCHEDULING_SLOT.total_seconds() / 3600
SCHEDULING_SLOTS_PER_DAY = 96

# Rolling horizon: how far each solve looks ahead, and how many slots are applied before the
# next solve (1 = re-solve every 15 minutes, the field default).
SCHEDULING_DEFAULT_HORIZON_SLOTS = 2 * SCHEDULING_SLOTS_PER_DAY
SCHEDULING_MAX_HORIZON_SLOTS = 7 * SCHEDULING_SLOTS_PER_DAY
SCHEDULING_DEFAULT_RESOLVE_EVERY_SLOTS = 1

# The LP solver (cvxpy's name for HiGHS).
SCHEDULING_LP_SOLVER = "HIGHS"
# Never warm-start: the LP often has several equally cheap schedules, and a warm start picks one
# by what the cached problem solved before, so the same inputs would give different schedules.
SCHEDULING_LP_WARM_START = False
# Import above the site's import limit is allowed (load the battery can't cover must still be
# served) but priced so high that the LP only does it when nothing else is possible.
SCHEDULING_IMPORT_LIMIT_PENALTY_PER_KWH = 1000.0
# Breaks the tie between exporting at a zero price and curtailing PV: export first.
SCHEDULING_CURTAILMENT_TIE_BREAK_PER_KWH = 1e-6
# Breaks ties that would cycle the battery for nothing (a lossless battery with no degradation
# cost can swap charge and discharge at no cost): per kWh charged or discharged.
SCHEDULING_CYCLING_TIE_BREAK_PER_KWH = 1e-5
# Solver results below this (kW) are rounded to zero.
SCHEDULING_POWER_TOLERANCE_KW = 1e-6

# Rule-based policy: slots priced at or below this quantile of the horizon's import prices
# charge from the grid; at or above the expensive quantile, the battery discharges to cover load.
SCHEDULING_RULE_CHEAP_PRICE_QUANTILE = 0.25
SCHEDULING_RULE_EXPENSIVE_PRICE_QUANTILE = 0.75

# Backtest: the forecast is day-ahead persistence (each slot = the same slot one day earlier), so
# the first day of the data is warm-up and isn't scored.
SCHEDULING_BACKTEST_PERSISTENCE_LAG_SLOTS = SCHEDULING_SLOTS_PER_DAY
# A backtest re-solves hourly by default: each LP solve costs tens of milliseconds, and a month at
# one solve per slot would take minutes.
SCHEDULING_BACKTEST_DEFAULT_RESOLVE_EVERY_SLOTS = 4
# Compiled LPs kept for reuse, one per problem shape (slot count, battery count, which limits are
# set, demand period count). A rolling horizon reuses one; its shrinking tail adds one per length.
SCHEDULING_LP_TEMPLATE_CACHE_SIZE = 256

# Backtest API limits. A 31-day backtest re-solving hourly takes ~9 s (one request); re-solving
# every 15 minutes, ~4x that.
SCHEDULING_BACKTEST_MAX_DAYS = 31
SCHEDULING_BACKTEST_MAX_BATTERIES = 4
SCHEDULING_BACKTEST_DEFAULT_HORIZON_HOURS = 48
SCHEDULING_BACKTEST_RESOLVE_MINUTES = (15, 30, 60, 120, 240)
# Series in the response are rounded to this many decimals (kW, %): enough for a chart.
SCHEDULING_BACKTEST_SERIES_DECIMALS = 2
