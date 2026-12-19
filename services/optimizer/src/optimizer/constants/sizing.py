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
