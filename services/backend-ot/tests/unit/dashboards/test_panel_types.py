"""
Unit tests for dashboards.panel_types.

Guards the panel-type catalog the UI builds its panel menu and editor from: every panel type is
listed once, in the DashboardPanel union's order; each type's target rule and target limits, the
most items of its other lists, and its numeric options' bounds and defaults are those of its panel
model (so the UI offers only what a save accepts); flags and choices are not numeric options.
"""

from typing import get_args

from constants.dashboards import (
    DASHBOARD_MAX_HISTOGRAM_BINS,
    DASHBOARD_MAX_HISTOGRAM_TARGETS,
    DASHBOARD_MAX_PANEL_TARGETS,
    DASHBOARD_MAX_STALE_AFTER_SECONDS,
    DASHBOARD_MAX_STAT_TARGETS,
    DASHBOARD_MAX_TABLE_TARGETS,
    DASHBOARD_MAX_THRESHOLDS,
    DASHBOARD_MIN_HISTOGRAM_BINS,
    DASHBOARD_MIN_STALE_AFTER_SECONDS,
    DASHBOARD_MIN_TABLE_ROWS,
)
from constants.historian import HISTORIAN_MAX_READINGS_PER_POINT
from dashboards.panel_types import panel_type_specs
from schemas.dashboards import PanelType
from schemas.dashboards.api import PanelNumberSpec, PanelTargetsSpec

SPECS = {spec.type: spec for spec in panel_type_specs()}


class TestTypes:
    def test_every_panel_type_once_in_union_order(self):
        assert [spec.type for spec in panel_type_specs()] == list(get_args(PanelType))


class TestTargets:
    def test_rules_and_limits_are_the_models(self):
        assert {panel_type: spec.targets for panel_type, spec in SPECS.items()} == {
            "timeseries": PanelTargetsSpec(accepts="series", min_items=1, max_items=DASHBOARD_MAX_PANEL_TARGETS),
            "stat": PanelTargetsSpec(accepts="series", min_items=1, max_items=DASHBOARD_MAX_STAT_TARGETS),
            "gauge": PanelTargetsSpec(accepts="series", min_items=1, max_items=1),
            "latest_table": PanelTargetsSpec(accepts="point", min_items=1, max_items=DASHBOARD_MAX_TABLE_TARGETS),
            "alarms": None,
            "text": None,
            "heatmap": PanelTargetsSpec(accepts="measured_point", min_items=1, max_items=1),
            "bar_gauge": PanelTargetsSpec(accepts="series", min_items=1, max_items=DASHBOARD_MAX_PANEL_TARGETS),
            "state_timeline": PanelTargetsSpec(accepts="status_point", min_items=1, max_items=DASHBOARD_MAX_PANEL_TARGETS),
            "table": PanelTargetsSpec(accepts="point", min_items=1, max_items=DASHBOARD_MAX_PANEL_TARGETS),
            "histogram": PanelTargetsSpec(accepts="measured_point", min_items=1, max_items=DASHBOARD_MAX_HISTOGRAM_TARGETS),
            "data_freshness": None,
        }


class TestOtherLists:
    def test_thresholds_and_devices_have_their_limits(self):
        assert SPECS["stat"].max_items == {"thresholds": DASHBOARD_MAX_THRESHOLDS}
        assert SPECS["bar_gauge"].max_items == {"thresholds": DASHBOARD_MAX_THRESHOLDS}
        assert SPECS["alarms"].max_items == {"device_ids": 100}
        assert SPECS["text"].max_items == {}


class TestNumbers:
    def test_bounds_and_defaults(self):
        assert SPECS["histogram"].numbers["bins"] == PanelNumberSpec(
            integer=True, minimum=DASHBOARD_MIN_HISTOGRAM_BINS, maximum=DASHBOARD_MAX_HISTOGRAM_BINS, default=20
        )
        assert SPECS["data_freshness"].numbers["stale_after_seconds"] == PanelNumberSpec(
            integer=True, minimum=DASHBOARD_MIN_STALE_AFTER_SECONDS, maximum=DASHBOARD_MAX_STALE_AFTER_SECONDS, default=60
        )
        assert SPECS["stat"].numbers["decimals"] == PanelNumberSpec(integer=True, minimum=0, maximum=6)
        assert SPECS["table"].numbers["max_rows"] == PanelNumberSpec(
            integer=True, minimum=DASHBOARD_MIN_TABLE_ROWS, maximum=HISTORIAN_MAX_READINGS_PER_POINT, default=HISTORIAN_MAX_READINGS_PER_POINT
        )

    def test_optional_unbounded_numbers_have_no_bounds(self):
        assert SPECS["gauge"].numbers["min"] == PanelNumberSpec(integer=False, default=0)
        assert SPECS["heatmap"].numbers["color_max"] == PanelNumberSpec(integer=False)

    def test_flags_choices_and_text_are_not_numbers(self):
        assert set(SPECS["timeseries"].numbers) == {"y_min", "y_max"}
        assert set(SPECS["bar_gauge"].numbers) == {"min", "max", "decimals"}
        assert SPECS["latest_table"].numbers == {}
