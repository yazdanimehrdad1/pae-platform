"""Fixed values of site dashboards (schemas/dashboards/, dashboards/)."""

import re
from typing import Literal

# Version of the stored DashboardDefinition shape.
DASHBOARD_SCHEMA_VERSION: Literal[1] = 1

# How many dashboards of a site the Sites page shows (ranks 1 to this).
DASHBOARD_MAX_RANK = 5

# The grid panels are placed on: its width in columns, and the last row a panel may start at.
DASHBOARD_GRID_COLUMNS = 24
DASHBOARD_MAX_GRID_ROWS = 500
# Tallest panel, in grid rows.
DASHBOARD_MAX_PANEL_HEIGHT = 40
# Most panels on one dashboard.
DASHBOARD_MAX_PANELS = 50

# Most targets (data series) per panel: the default, then the panel types with their own limit.
DASHBOARD_MAX_PANEL_TARGETS = 12
DASHBOARD_MAX_STAT_TARGETS = 6
DASHBOARD_MAX_TABLE_TARGETS = 30
DASHBOARD_MAX_HISTOGRAM_TARGETS = 4

# A table panel shows at least this many rows.
DASHBOARD_MIN_TABLE_ROWS = 10
# Most thresholds one panel may define.
DASHBOARD_MAX_THRESHOLDS = 5
# Bin count range of a histogram panel.
DASHBOARD_MIN_HISTOGRAM_BINS = 5
DASHBOARD_MAX_HISTOGRAM_BINS = 100
# Range of a data freshness panel's "stale after" setting, in seconds (up to one day).
DASHBOARD_MIN_STALE_AFTER_SECONDS = 10
DASHBOARD_MAX_STALE_AFTER_SECONDS = 86400

# A panel's id, a dashboard variable's name, and a colour (#rrggbb).
DASHBOARD_PANEL_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
DASHBOARD_VARIABLE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
DASHBOARD_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
