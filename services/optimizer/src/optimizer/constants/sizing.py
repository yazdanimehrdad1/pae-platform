"""BESS sizing: limits and defaults."""

from datetime import timedelta

# The profile resolution every study is resampled to (demand charges bill 15-minute means).
SIZING_SLOT = timedelta(minutes=15)
SIZING_SLOT_HOURS = SIZING_SLOT.total_seconds() / 3600

# Historian reads: one backend-ot timeseries call per chunk. backend-ot thins a long window to
# max_points (keeping the extremes); a week at 5000 points is ~2-minute spacing.
SIZING_HISTORIAN_CHUNK = timedelta(days=7)
SIZING_HISTORIAN_CHUNK_MAX_POINTS = 5000

# The longest history one study may read (a year plus a margin).
SIZING_MAX_HISTORY_DAYS = 400
# Below this, a study can't run (too little to size anything).
SIZING_MIN_HISTORY_DAYS = 7
# Below this, the checklist warns: seasons and every month's demand charge aren't covered.
SIZING_FULL_YEAR_DAYS = 330
# A manually entered profile: at most this many samples (a year at 5 minutes is 105,120).
SIZING_MANUAL_MAX_SAMPLES = 120_000
# The data-quality warning threshold: share of 15-minute slots that had no reading.
SIZING_GAP_WARNING_FRACTION = 0.05

# Candidate sizes: at most this many power x energy pairs per run (runtime grows linearly).
SIZING_MAX_CANDIDATES = 60
# Suggested candidates when the user leaves them empty: power as a share of the profile's peak,
# times these durations (hours of storage at full power).
SIZING_SUGGESTED_POWER_FRACTIONS = (0.1, 0.2, 0.3, 0.4)
SIZING_SUGGESTED_DURATIONS_H = (1.0, 2.0, 4.0)

# Peak shaving: bisection steps per month for the lowest import target the battery can hold.
SIZING_PEAK_TARGET_SEARCH_STEPS = 18
# Tolerance (kW) when checking that grid import stayed at or below the target.
SIZING_PEAK_TARGET_TOLERANCE_KW = 1e-6

# PV aligned onto the load's slots: a run refuses when the PV data (first to last reading) spans
# less than this share of the load's dates. Coarser data (hourly) is interpolated.
SIZING_PV_MIN_COVERAGE = 0.5
# Suggested sizes with grid limits: multiples of the worst excess kW (power) and of the battery
# that covers the worst day's excess energy (energy); below 1 too, so the table shows where a
# size stops meeting the limits.
SIZING_SUGGESTED_LIMIT_POWER_FACTORS = (0.5, 0.75, 1.0, 1.5)
SIZING_SUGGESTED_LIMIT_ENERGY_FACTORS = (0.5, 0.75, 1.0, 1.5)
# The smallest suggested energy, in hours at the suggested power (a short excess still needs some).
SIZING_SUGGESTED_MIN_DURATION_H = 0.5
# A size meets the PV curtailment allowance within this many percentage points.
SIZING_CURTAILMENT_TOLERANCE_PCT = 1e-6
# With PV, the battery keeps a reserve for the import over the target in this many slots ahead
# (24 hours) and uses the rest of its charge for the load.
SIZING_RESERVE_LOOKAHEAD_SLOTS = 96

# A battery within this many kW of its rated power counts as "at full power" when the results
# say why a size fell short.
SIZING_POWER_LIMIT_TOLERANCE_KW = 0.01

# The data preview ("Show my data"): the months each group of average days covers (all the
# data, then northern-hemisphere seasons: the sites are in the US), and the first weekend day
# (Monday = 0).
SIZING_PREVIEW_SEASONS: dict[str, tuple[int, ...]] = {
    "All data,": tuple(range(1, 13)),
    "Summer (Jun-Aug)": (6, 7, 8),
    "Winter (Dec-Feb)": (12, 1, 2),
}
SIZING_PREVIEW_FIRST_WEEKEND_DAY = 5
