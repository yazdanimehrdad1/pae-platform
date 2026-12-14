"""Fixed values for reading, charting and exporting stored readings (the Historian and every chart).

How charts sample long windows is explained in helpers/sampling/README.md.
"""

from datetime import timedelta

# --- Raw reads -----------------------------------------------------------------------------------

# Most readings per point one raw read returns (the timeseries `limit` query parameter); dashboard
# panels reuse it.
HISTORIAN_MAX_READINGS_PER_POINT = 10000

# Longest window the heatmap and histogram endpoints aggregate in one request (3M is the longest
# time_range).
HISTORIAN_AGGREGATE_MAX_WINDOW = timedelta(days=400)

# --- Chart sampling (helpers/sampling/) ----------------------------------------------------------

# A chart window up to this long gets every reading at its actual timestamp; a longer one gets plot
# values. Decided by the window's length, never by how many readings it holds.
HISTORIAN_RAW_READINGS_MAX_WINDOW = timedelta(days=1)

# Bounds of the `max_points` query parameter: how many plot values a chart series may use.
HISTORIAN_PLOT_MIN_POINTS = 100
HISTORIAN_PLOT_MAX_POINTS = 5000

# Plot values kept per slice of a long window: its first, last, lowest and highest reading.
HISTORIAN_PLOT_SAMPLES_PER_SLICE = 4

# Lining up series from several devices (helpers/sampling/alignment.py): timestamps this close
# (one poll cycle across devices) collapse into one aligned sample.
HISTORIAN_ALIGN_TIMESTAMP_TOLERANCE = timedelta(seconds=1)
# A value is carried forward for up to this many poll intervals after it was read, so one missed
# poll doesn't blank a combined series.
HISTORIAN_ALIGN_MAX_GAP_POLL_INTERVALS = 3

# --- Export (POST /api/historian-exports/site/{site_id}) -------------------------------------------

# Most trends one export may hold (the Historian page shows at most 8); one CSV file each.
HISTORIAN_EXPORT_MAX_TRENDS_PER_EXPORT = 8
# Most points one exported trend may hold (one CSV column each).
HISTORIAN_EXPORT_MAX_POINTS_PER_TREND = 50
# Most readings one export reads, all trends together; a bigger export is refused (400) before any
# file is built.
HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT = 500_000
