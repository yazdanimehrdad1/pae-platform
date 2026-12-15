"""
What a site dashboard shows: its default time range, refresh and panels (a dashboard definition).

The UI builds and arranges it; backend-ot only stores it and checks that everything it names is on
the site. Panels are a discriminated union on `type`; each panel lists its data as targets (a point
or one bit of it, a site function's series, or an intelli-gateway forecast series) and is placed on
a DASHBOARD_GRID_COLUMNS-wide grid. Targets name devices and points by id: dashboards are per site for now
(templates across sites would add a device reference later).
"""

from typing import Annotated, ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from constants.dashboards import (
    DASHBOARD_COLOR_PATTERN,
    DASHBOARD_GRID_COLUMNS,
    DASHBOARD_MAX_GRID_ROWS,
    DASHBOARD_MAX_HISTOGRAM_BINS,
    DASHBOARD_MAX_HISTOGRAM_TARGETS,
    DASHBOARD_MAX_PANEL_HEIGHT,
    DASHBOARD_MAX_PANEL_TARGETS,
    DASHBOARD_MAX_PANELS,
    DASHBOARD_MAX_STALE_AFTER_SECONDS,
    DASHBOARD_MAX_STAT_TARGETS,
    DASHBOARD_MAX_TABLE_TARGETS,
    DASHBOARD_MAX_THRESHOLDS,
    DASHBOARD_MIN_HISTOGRAM_BINS,
    DASHBOARD_MIN_STALE_AFTER_SECONDS,
    DASHBOARD_MIN_TABLE_ROWS,
    DASHBOARD_PANEL_ID_PATTERN,
    DASHBOARD_SCHEMA_VERSION,
    DASHBOARD_VARIABLE_NAME_PATTERN,
)
from constants.historian import HISTORIAN_MAX_READINGS_PER_POINT
from helpers.common.date_time import TimeRange
from schemas.api_models.alarms import AlarmSeverity

RefreshSeconds = Literal[0, 10, 30, 60, 300, 900]
"""How often the dashboard reloads its data; 0 is never (only on request)."""

Reduce = Literal["last", "min", "max", "avg"]
"""How a stat or gauge turns a target's series over the dashboard's time range into one number."""

TargetRule = Literal["series", "point", "measured_point", "status_point"]
"""What a panel's targets may be: any series (a point or one bit of it, a site function's series, a
forecast), a point (or one bit of it), a measured point (whole, its readings stored: see
helpers.reads.aggregate_readings), or a status point (enum or bool, or one bit of a bitfield)."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _valid_color(color: str | None) -> str | None:
    if color is not None and not DASHBOARD_COLOR_PATTERN.match(color):
        raise ValueError("color must be #rrggbb")
    return color


# --- Targets -----------------------------------------------------------------------------


class _Target(_Strict):
    label: str | None = Field(None, max_length=100, description="Defaults to the point's or series' name")
    color: str | None = Field(None, description="#rrggbb; defaults to the panel's palette")

    @field_validator("color")
    @classmethod
    def _check_color(cls, color: str | None) -> str | None:
        return _valid_color(color)


class PointTarget(_Target):
    """A point of the site, or one bit of a bitfield/status point."""

    kind: Literal["point"]
    point_id: int
    bit: int | None = Field(None, ge=0, le=63, description="One bit of a bitfield point; null for the whole value")


class SiteFunctionTarget(_Target):
    """One series of a series site function the site's profile offers."""

    kind: Literal["site_function"]
    function: str = Field(..., min_length=1, max_length=100)
    device_id: int | None = Field(None, description="Required for a device function, not allowed otherwise")
    series_index: int = Field(0, ge=0, le=50, description="Which of the function's series (0: the first)")


class PvForecastTarget(_Target):
    """A PV forecast series from intelli-gateway: the site's, or one PV device's."""

    kind: Literal["pv_forecast"]
    variable: str = Field(..., description="The forecast variable, e.g. pv_ac_kw or ghi")
    device_id: int | None = Field(None, description="A PV device; null for the site total or weather")

    @field_validator("variable")
    @classmethod
    def _check_variable(cls, variable: str) -> str:
        if not DASHBOARD_VARIABLE_NAME_PATTERN.match(variable):
            raise ValueError("variable must be lower-case letters, digits and _")
        return variable


class LoadForecastTarget(_Target):
    """The site load forecast from intelli-gateway (site total only)."""

    kind: Literal["load_forecast"]
    variable: str = Field(..., description="The forecast variable, e.g. load_kw")

    @field_validator("variable")
    @classmethod
    def _check_variable(cls, variable: str) -> str:
        if not DASHBOARD_VARIABLE_NAME_PATTERN.match(variable):
            raise ValueError("variable must be lower-case letters, digits and _")
        return variable


DashboardTarget = Annotated[
    PointTarget | SiteFunctionTarget | PvForecastTarget | LoadForecastTarget, Field(discriminator="kind")
]
TargetKind = Literal["point", "site_function", "pv_forecast", "load_forecast"]


# --- Panels ------------------------------------------------------------------------------


class GridPosition(_Strict):
    """Where a panel sits: column x (from 0), row y, width w columns, height h rows; x + w fits the grid."""

    x: int = Field(..., ge=0, lt=DASHBOARD_GRID_COLUMNS)
    y: int = Field(..., ge=0, le=DASHBOARD_MAX_GRID_ROWS)
    w: int = Field(..., ge=1, le=DASHBOARD_GRID_COLUMNS)
    h: int = Field(..., ge=1, le=DASHBOARD_MAX_PANEL_HEIGHT)

    @model_validator(mode="after")
    def _fits(self) -> Self:
        if self.x + self.w > DASHBOARD_GRID_COLUMNS:
            raise ValueError(f"x + w must be at most {DASHBOARD_GRID_COLUMNS}")
        return self


class Threshold(_Strict):
    """From `value` up (until the next threshold), the number is drawn in `color`."""

    value: float
    color: str

    @field_validator("color")
    @classmethod
    def _check_color(cls, color: str | None) -> str | None:
        return _valid_color(color)


def _sorted_thresholds(thresholds: list[Threshold]) -> list[Threshold]:
    values = [threshold.value for threshold in thresholds]
    if values != sorted(values) or len(set(values)) != len(values):
        raise ValueError("thresholds must be in increasing order of value, without repeats")
    return thresholds


class _Panel(_Strict):
    target_rule: ClassVar[TargetRule | None] = None
    """What its targets may be (dashboards.validation checks it); None for a panel without targets."""

    id: str = Field(..., description="Identifier within the dashboard: lower-case letters, digits, _ and -")
    title: str = Field("", max_length=200)
    grid: GridPosition

    @field_validator("id")
    @classmethod
    def _check_id(cls, panel_id: str) -> str:
        if not DASHBOARD_PANEL_ID_PATTERN.match(panel_id):
            raise ValueError("id must use only a-z, 0-9, _ and - (at most 40 characters)")
        return panel_id


class TimeseriesPanel(_Panel):
    """A time chart of its targets over the dashboard's time range."""

    target_rule: ClassVar[TargetRule | None] = "series"

    type: Literal["timeseries"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_PANEL_TARGETS)
    style: Literal["line", "step"] = "line"
    y_min: float | None = Field(None, description="Fixed bottom of the value axis; null: automatic")
    y_max: float | None = Field(None, description="Fixed top of the value axis; null: automatic")
    show_legend: bool = True

    @model_validator(mode="after")
    def _axis_bounds(self) -> Self:
        if self.y_min is not None and self.y_max is not None and self.y_min >= self.y_max:
            raise ValueError("y_min must be below y_max")
        return self


class StatPanel(_Panel):
    """One big number per target: its value over the dashboard's time range, reduced."""

    target_rule: ClassVar[TargetRule | None] = "series"

    type: Literal["stat"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_STAT_TARGETS)
    reduce: Reduce = "last"
    decimals: int | None = Field(None, ge=0, le=6, description="null: automatic")
    unit: str | None = Field(None, max_length=20, description="Shown after the number; null: the point's unit")
    thresholds: list[Threshold] = Field(default_factory=list, max_length=DASHBOARD_MAX_THRESHOLDS)
    show_sparkline: bool = True

    @field_validator("thresholds")
    @classmethod
    def _check_thresholds(cls, thresholds: list[Threshold]) -> list[Threshold]:
        return _sorted_thresholds(thresholds)


class GaugePanel(_Panel):
    """One target's reduced value on a dial between min and max."""

    target_rule: ClassVar[TargetRule | None] = "series"

    type: Literal["gauge"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=1)
    reduce: Reduce = "last"
    min: float = 0
    max: float = 100
    decimals: int | None = Field(None, ge=0, le=6)
    unit: str | None = Field(None, max_length=20)
    thresholds: list[Threshold] = Field(default_factory=list, max_length=DASHBOARD_MAX_THRESHOLDS)

    @field_validator("thresholds")
    @classmethod
    def _check_thresholds(cls, thresholds: list[Threshold]) -> list[Threshold]:
        return _sorted_thresholds(thresholds)

    @model_validator(mode="after")
    def _range(self) -> Self:
        if self.min >= self.max:
            raise ValueError("min must be below max")
        return self


class LatestTablePanel(_Panel):
    """The latest reading of each point target: name, value, unit and when it was read."""

    target_rule: ClassVar[TargetRule | None] = "point"

    type: Literal["latest_table"]
    targets: list[PointTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_TABLE_TARGETS)
    show_device: bool = True
    show_time: bool = True


class AlarmsPanel(_Panel):
    """The site's active alarms (and recent events), optionally of one severity or some devices."""

    type: Literal["alarms"]
    severity: AlarmSeverity | None = Field(None, description="Only this severity; null for all")
    device_ids: list[int] = Field(default_factory=list, max_length=100, description="Only these devices; empty for all")
    show_recent: bool = Field(True, description="Also list alarms that cleared recently")


class TextPanel(_Panel):
    """Markdown text: notes, instructions, links."""

    type: Literal["text"]
    body: str = Field("", max_length=10000)


def _optional_range(lower: float | None, upper: float | None, names: str) -> None:
    if lower is not None and upper is not None and lower >= upper:
        raise ValueError(f"{names} must be in increasing order")


class HeatmapPanel(_Panel):
    """One measured analog point's hourly average, day by hour of day, over the time range (computed
    by backend-ot from every reading, in the site's time zone)."""

    target_rule: ClassVar[TargetRule | None] = "measured_point"

    type: Literal["heatmap"]
    targets: list[PointTarget] = Field(..., min_length=1, max_length=1)
    decimals: int | None = Field(None, ge=0, le=6)
    unit: str | None = Field(None, max_length=20)
    color_min: float | None = Field(None, description="Value drawn in the lightest colour; null: the lowest average")
    color_max: float | None = Field(None, description="Value drawn in the darkest colour; null: the highest average")

    @model_validator(mode="after")
    def _color_range(self) -> Self:
        _optional_range(self.color_min, self.color_max, "color_min and color_max")
        return self


class BarGaugePanel(_Panel):
    """Each target's reduced value as a bar between min and max, all on one scale."""

    target_rule: ClassVar[TargetRule | None] = "series"

    type: Literal["bar_gauge"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_PANEL_TARGETS)
    reduce: Reduce = "last"
    min: float = 0
    max: float = 100
    orientation: Literal["horizontal", "vertical"] = "horizontal"
    decimals: int | None = Field(None, ge=0, le=6)
    unit: str | None = Field(None, max_length=20)
    thresholds: list[Threshold] = Field(default_factory=list, max_length=DASHBOARD_MAX_THRESHOLDS)

    @field_validator("thresholds")
    @classmethod
    def _check_thresholds(cls, thresholds: list[Threshold]) -> list[Threshold]:
        return _sorted_thresholds(thresholds)

    @model_validator(mode="after")
    def _range(self) -> Self:
        if self.min >= self.max:
            raise ValueError("min must be below max")
        return self


class StateTimelinePanel(_Panel):
    """Status points (enum, bool, or one bit of a bitfield) as coloured bands of their named states
    over the time range, one lane per target."""

    target_rule: ClassVar[TargetRule | None] = "status_point"

    type: Literal["state_timeline"]
    targets: list[PointTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_PANEL_TARGETS)
    show_legend: bool = True


class TablePanel(_Panel):
    """Every reading of its points over the time range, one row per time and one column per point
    (the newest `max_rows` per point), with a CSV download."""

    target_rule: ClassVar[TargetRule | None] = "point"

    type: Literal["table"]
    targets: list[PointTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_PANEL_TARGETS)
    newest_first: bool = True
    max_rows: int = Field(
        HISTORIAN_MAX_READINGS_PER_POINT,
        ge=DASHBOARD_MIN_TABLE_ROWS,
        le=HISTORIAN_MAX_READINGS_PER_POINT,
        description="Most readings per point, the newest",
    )


class HistogramPanel(_Panel):
    """How often each measured analog point's readings fall in each of `bins` equal buckets between
    min and max (computed by backend-ot from every reading)."""

    target_rule: ClassVar[TargetRule | None] = "measured_point"

    type: Literal["histogram"]
    targets: list[PointTarget] = Field(..., min_length=1, max_length=DASHBOARD_MAX_HISTOGRAM_TARGETS)
    bins: int = Field(20, ge=DASHBOARD_MIN_HISTOGRAM_BINS, le=DASHBOARD_MAX_HISTOGRAM_BINS)
    min: float | None = Field(None, description="Lower edge of the first bucket; null: the lowest reading")
    max: float | None = Field(None, description="Upper edge of the last bucket; null: the highest reading")
    decimals: int | None = Field(None, ge=0, le=6)
    unit: str | None = Field(None, max_length=20)

    @model_validator(mode="after")
    def _range(self) -> Self:
        _optional_range(self.min, self.max, "min and max")
        return self


class DataFreshnessPanel(_Panel):
    """When each device was last read (its newest measured reading), marked stale after
    `stale_after_seconds`."""

    type: Literal["data_freshness"]
    device_ids: list[int] = Field(default_factory=list, max_length=100, description="Only these devices; empty for all")
    stale_after_seconds: int = Field(60, ge=DASHBOARD_MIN_STALE_AFTER_SECONDS, le=DASHBOARD_MAX_STALE_AFTER_SECONDS)


DashboardPanel = Annotated[
    TimeseriesPanel
    | StatPanel
    | GaugePanel
    | LatestTablePanel
    | AlarmsPanel
    | TextPanel
    | HeatmapPanel
    | BarGaugePanel
    | StateTimelinePanel
    | TablePanel
    | HistogramPanel
    | DataFreshnessPanel,
    Field(discriminator="type"),
]
PanelType = Literal[
    "timeseries",
    "stat",
    "gauge",
    "latest_table",
    "alarms",
    "text",
    "heatmap",
    "bar_gauge",
    "state_timeline",
    "table",
    "histogram",
    "data_freshness",
]


# --- Dashboard ---------------------------------------------------------------------------


class DashboardTime(_Strict):
    """The time range the dashboard opens with: the last `range` up to now. Viewers can change it
    on the page without saving."""

    range: TimeRange = "1D"
    refresh_seconds: RefreshSeconds = 60


class DashboardDefinition(_Strict):
    """A dashboard: its default time range and its panels, placed on the grid."""

    schema_version: Literal[1] = DASHBOARD_SCHEMA_VERSION
    time: DashboardTime = Field(default_factory=DashboardTime)
    panels: list[DashboardPanel] = Field(default_factory=list, max_length=DASHBOARD_MAX_PANELS)

    @model_validator(mode="after")
    def _unique_panel_ids(self) -> Self:
        panel_ids = [panel.id for panel in self.panels]
        duplicates = sorted({panel_id for panel_id in panel_ids if panel_ids.count(panel_id) > 1})
        if duplicates:
            raise ValueError(f"panel ids must be unique: {', '.join(duplicates)}")
        return self
