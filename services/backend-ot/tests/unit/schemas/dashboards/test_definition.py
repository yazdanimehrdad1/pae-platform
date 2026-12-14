"""
Unit tests for schemas.dashboards.definition.

Guards what a dashboard definition accepts on its own (before it is checked against a site):
panels stay inside the grid, panel ids are well-formed and unique, colors are #rrggbb, thresholds
increase, ranges are ordered, panel types take only their own fields, and the defaults hold.
"""

import pytest
from pydantic import ValidationError

from constants.dashboards import (
    DASHBOARD_GRID_COLUMNS,
    DASHBOARD_MAX_HISTOGRAM_TARGETS,
    DASHBOARD_MAX_PANELS,
    DASHBOARD_MIN_HISTOGRAM_BINS,
)
from schemas.dashboards import (
    BarGaugePanel,
    DashboardDefinition,
    DataFreshnessPanel,
    GaugePanel,
    GridPosition,
    HeatmapPanel,
    HistogramPanel,
    LatestTablePanel,
    PointTarget,
    StateTimelinePanel,
    StatPanel,
    TablePanel,
    TextPanel,
    Threshold,
    TimeseriesPanel,
)

GRID = GridPosition(x=0, y=0, w=6, h=4)
POINT = PointTarget(kind="point", point_id=1)


def text(panel_id: str) -> TextPanel:
    return TextPanel(type="text", id=panel_id, grid=GRID)


class TestDefaults:
    def test_new_dashboard_is_empty_last_day_refreshed_every_minute(self):
        definition = DashboardDefinition()
        assert definition.schema_version == 1
        assert definition.panels == []
        assert (definition.time.range, definition.time.refresh_seconds) == ("1D", 60)

    def test_round_trips_through_json(self):
        definition = DashboardDefinition(panels=[
            TimeseriesPanel(type="timeseries", id="power", grid=GRID, targets=[POINT]),
            StatPanel(type="stat", id="soc", grid=GRID, targets=[POINT], thresholds=[Threshold(value=20, color="#ff0000")]),
        ])
        assert DashboardDefinition.model_validate(definition.model_dump(mode="json")) == definition


class TestGrid:
    def test_panel_must_fit_the_columns(self):
        with pytest.raises(ValidationError, match="x \\+ w"):
            GridPosition(x=DASHBOARD_GRID_COLUMNS - 2, y=0, w=4, h=4)

    def test_full_width_fits(self):
        assert GridPosition(x=0, y=0, w=DASHBOARD_GRID_COLUMNS, h=1).w == DASHBOARD_GRID_COLUMNS

    @pytest.mark.parametrize("field", ["w", "h"])
    def test_size_is_at_least_one(self, field: str):
        with pytest.raises(ValidationError):
            GridPosition.model_validate(GRID.model_dump() | {field: 0})


class TestPanels:
    def test_panel_ids_unique(self):
        with pytest.raises(ValidationError, match="panel ids must be unique: a"):
            DashboardDefinition(panels=[text("a"), text("a")])

    @pytest.mark.parametrize("panel_id", ["", "Upper", "has space", "x" * 41])
    def test_bad_panel_id(self, panel_id: str):
        with pytest.raises(ValidationError):
            text(panel_id)

    def test_at_most_max_panels(self):
        with pytest.raises(ValidationError):
            DashboardDefinition(panels=[text(f"p{index}") for index in range(DASHBOARD_MAX_PANELS + 1)])

    def test_timeseries_needs_a_target(self):
        with pytest.raises(ValidationError):
            TimeseriesPanel(type="timeseries", id="t", grid=GRID, targets=[])

    def test_gauge_takes_one_target_and_an_ordered_range(self):
        with pytest.raises(ValidationError):
            GaugePanel(type="gauge", id="g", grid=GRID, targets=[POINT, POINT])
        with pytest.raises(ValidationError, match="min must be below max"):
            GaugePanel(type="gauge", id="g", grid=GRID, targets=[POINT], min=10, max=10)

    def test_axis_bounds_ordered(self):
        with pytest.raises(ValidationError, match="y_min must be below y_max"):
            TimeseriesPanel(type="timeseries", id="t", grid=GRID, targets=[POINT], y_min=5, y_max=1)

    def test_latest_table_takes_points_only(self):
        raw = LatestTablePanel(type="latest_table", id="t", grid=GRID, targets=[POINT]).model_dump(mode="json")
        raw["targets"] = [{"kind": "site_function", "function": "site-poi-power"}]
        with pytest.raises(ValidationError):
            LatestTablePanel.model_validate(raw)

    def test_unknown_fields_are_refused(self):
        raw = text("a").model_dump(mode="json") | {"colour": "red"}
        with pytest.raises(ValidationError):
            TextPanel.model_validate(raw)


class TestColorsAndThresholds:
    @pytest.mark.parametrize("color", ["red", "#fff", "#12345g"])
    def test_bad_color(self, color: str):
        with pytest.raises(ValidationError, match="#rrggbb"):
            PointTarget(kind="point", point_id=1, color=color)

    def test_thresholds_increase(self):
        thresholds = [Threshold(value=50, color="#00ff00"), Threshold(value=10, color="#ff0000")]
        with pytest.raises(ValidationError, match="increasing order"):
            StatPanel(type="stat", id="s", grid=GRID, targets=[POINT], thresholds=thresholds)

    def test_thresholds_do_not_repeat(self):
        thresholds = [Threshold(value=10, color="#00ff00"), Threshold(value=10, color="#ff0000")]
        with pytest.raises(ValidationError, match="without repeats"):
            StatPanel(type="stat", id="s", grid=GRID, targets=[POINT], thresholds=thresholds)


class TestNewPanelTypes:
    def test_heatmap_takes_one_point_and_an_ordered_colour_range(self):
        with pytest.raises(ValidationError):
            HeatmapPanel(type="heatmap", id="h", grid=GRID, targets=[POINT, POINT])
        with pytest.raises(ValidationError, match="color_min and color_max"):
            HeatmapPanel(type="heatmap", id="h", grid=GRID, targets=[POINT], color_min=5, color_max=5)
        assert HeatmapPanel(type="heatmap", id="h", grid=GRID, targets=[POINT], color_min=0).color_max is None

    def test_bar_gauge_defaults_and_range(self):
        panel = BarGaugePanel(type="bar_gauge", id="b", grid=GRID, targets=[POINT])
        assert (panel.reduce, panel.min, panel.max, panel.orientation) == ("last", 0, 100, "horizontal")
        with pytest.raises(ValidationError, match="min must be below max"):
            BarGaugePanel(type="bar_gauge", id="b", grid=GRID, targets=[POINT], min=1, max=0)

    def test_histogram_bins_targets_and_range(self):
        assert HistogramPanel(type="histogram", id="h", grid=GRID, targets=[POINT]).bins == 20
        with pytest.raises(ValidationError):
            HistogramPanel(type="histogram", id="h", grid=GRID, targets=[POINT], bins=DASHBOARD_MIN_HISTOGRAM_BINS - 1)
        with pytest.raises(ValidationError):
            HistogramPanel(type="histogram", id="h", grid=GRID, targets=[POINT] * (DASHBOARD_MAX_HISTOGRAM_TARGETS + 1))
        with pytest.raises(ValidationError, match="min and max"):
            HistogramPanel(type="histogram", id="h", grid=GRID, targets=[POINT], min=2, max=1)

    @pytest.mark.parametrize("panel_type", ["state_timeline", "table", "heatmap", "histogram"])
    def test_point_only_panels_refuse_site_functions(self, panel_type: str):
        raw = {
            "type": panel_type,
            "id": "p",
            "grid": GRID.model_dump(),
            "targets": [{"kind": "site_function", "function": "site-poi-power"}],
        }
        with pytest.raises(ValidationError):
            DashboardDefinition.model_validate({"panels": [raw]})

    def test_data_freshness_stale_after_bounds(self):
        assert DataFreshnessPanel(type="data_freshness", id="f", grid=GRID).stale_after_seconds == 60
        with pytest.raises(ValidationError):
            DataFreshnessPanel(type="data_freshness", id="f", grid=GRID, stale_after_seconds=5)

    def test_all_new_types_round_trip(self):
        definition = DashboardDefinition(panels=[
            HeatmapPanel(type="heatmap", id="a", grid=GRID, targets=[POINT]),
            BarGaugePanel(type="bar_gauge", id="b", grid=GRID, targets=[POINT], orientation="vertical"),
            StateTimelinePanel(type="state_timeline", id="c", grid=GRID, targets=[POINT]),
            TablePanel(type="table", id="d", grid=GRID, targets=[POINT], newest_first=False),
            HistogramPanel(type="histogram", id="e", grid=GRID, targets=[POINT], bins=10),
            DataFreshnessPanel(type="data_freshness", id="f", grid=GRID, device_ids=[3]),
        ])
        assert DashboardDefinition.model_validate(definition.model_dump(mode="json")) == definition
