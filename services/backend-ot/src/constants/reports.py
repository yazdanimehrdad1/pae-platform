"""Fixed values of the reports module (reports/, schemas/reports/)."""

from __future__ import annotations

import re
from datetime import timedelta
from typing import TYPE_CHECKING, Literal

from constants.historian import HISTORIAN_PLOT_MIN_POINTS

if TYPE_CHECKING:
    from schemas.reports.definition import PointStat

# Versions of the stored ReportDefinition and ReportSnapshot shapes.
REPORT_DEFINITION_SCHEMA_VERSION: Literal[1] = 1
REPORT_SNAPSHOT_SCHEMA_VERSION: Literal[1] = 1

# --- Definition (a template's content) -----------------------------------------------------------

# Most blocks in one report.
REPORT_MAX_BLOCKS = 30
# Most series in a chart block, numbers in a kpi block, points in a point stats table.
REPORT_MAX_CHART_SERIES = 8
REPORT_MAX_KPI_ITEMS = 12
REPORT_MAX_TABLE_POINTS = 20
# Plot values per chart series: the range a chart block may ask for, and its default. The minimum
# is the charts' own (the readings endpoints' `max_points`).
REPORT_MIN_CHART_POINTS = HISTORIAN_PLOT_MIN_POINTS
REPORT_MAX_CHART_POINTS = 2000
REPORT_DEFAULT_CHART_POINTS = 500
# Most rows an alarm events table block lists.
REPORT_MAX_ALARM_ROWS = 1000
# A block's id: lower-case letters, digits and '_', starting with a letter.
REPORT_BLOCK_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
# Statistics a point stats table shows when its definition names none.
REPORT_DEFAULT_TABLE_STATS: list[PointStat] = ["min", "max", "avg", "last"]

# Longest window one report covers.
REPORT_MAX_WINDOW_DAYS = 92
REPORT_MAX_WINDOW = timedelta(days=REPORT_MAX_WINDOW_DAYS)

# --- Runs --------------------------------------------------------------------------------------

# A run still generating this long after it started was interrupted: the report worker fails it.
REPORT_RUN_STALE_AFTER = timedelta(minutes=15)
# Name of a run whose request names neither a name nor a template.
REPORT_AD_HOC_RUN_NAME = "Custom report"
# What a text block's variable shows when its value is missing.
REPORT_TEXT_MISSING_VALUE = "—"
# A kpi of a site function result: the unit shown, from the result field's name suffix.
REPORT_KPI_FIELD_UNIT_SUFFIXES = (
    ("_mwh", "MWh"),
    ("_kwh", "kWh"),
    ("_mw", "MW"),
    ("_kw", "kW"),
    ("_pct", "%"),
    ("_hours", "h"),
)

# --- Schedules ---------------------------------------------------------------------------------

# A schedule's time of day on the site's clock: "HH:MM", 24-hour.
REPORT_SCHEDULE_TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
# Upper bounds of a schedule's own report pruning: keep the last N reports, or those of the last N days.
REPORT_SCHEDULE_MAX_KEEP_LAST = 1000
REPORT_SCHEDULE_MAX_KEEP_DAYS = 3650
# Weekday names of a weekly cadence's cron trigger, Monday first (indexed by Python's weekday()).
REPORT_SCHEDULE_WEEKDAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
