"""
What a site dashboard shows: its default time range, refresh and panels (a dashboard definition).

The UI builds and arranges it; backend-ot only stores it and checks that everything it names is on
the site. Panels are a discriminated union on `type`; each panel lists its data as targets (a point
or one bit of it, a site function's series, or an intelli-gateway forecast series) and is placed on
a GRID_COLUMNS-wide grid. Targets name devices and points by id: dashboards are per site for now
(templates across sites would add a device reference later).
"""

import re
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from helpers.common.date_time import TimeRange
from schemas.api_models.alarms import AlarmSeverity

DASHBOARD_SCHEMA_VERSION = 1

GRID_COLUMNS = 24
MAX_GRID_ROWS = 500
MAX_PANEL_HEIGHT = 40
MAX_PANELS = 50
MAX_PANEL_TARGETS = 12
MAX_STAT_TARGETS = 6
MAX_TABLE_TARGETS = 30
MAX_THRESHOLDS = 5

PANEL_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
VARIABLE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")

RefreshSeconds = Literal[0, 10, 30, 60, 300, 900]
"""How often the dashboard reloads its data; 0 is never (only on request)."""

Reduce = Literal["last", "min", "max", "avg"]
"""How a stat or gauge turns a target's series over the dashboard's time range into one number."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _valid_color(color: str | None) -> str | None:
    if color is not None and not COLOR_PATTERN.match(color):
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
        if not VARIABLE_PATTERN.match(variable):
            raise ValueError("variable must be lower-case letters, digits and _")
        return variable


class LoadForecastTarget(_Target):
    """The site load forecast from intelli-gateway (site total only)."""

    kind: Literal["load_forecast"]
    variable: str = Field(..., description="The forecast variable, e.g. load_kw")

    @field_validator("variable")
    @classmethod
    def _check_variable(cls, variable: str) -> str:
        if not VARIABLE_PATTERN.match(variable):
            raise ValueError("variable must be lower-case letters, digits and _")
        return variable


DashboardTarget = Annotated[
    PointTarget | SiteFunctionTarget | PvForecastTarget | LoadForecastTarget, Field(discriminator="kind")
]
TargetKind = Literal["point", "site_function", "pv_forecast", "load_forecast"]


# --- Panels ------------------------------------------------------------------------------


class GridPosition(_Strict):
    """Where a panel sits: column x (0..GRID_COLUMNS-1), row y, width w columns, height h rows."""

    x: int = Field(..., ge=0, lt=GRID_COLUMNS)
    y: int = Field(..., ge=0, le=MAX_GRID_ROWS)
    w: int = Field(..., ge=1, le=GRID_COLUMNS)
    h: int = Field(..., ge=1, le=MAX_PANEL_HEIGHT)

    @model_validator(mode="after")
    def _fits(self) -> Self:
        if self.x + self.w > GRID_COLUMNS:
            raise ValueError(f"x + w must be at most {GRID_COLUMNS}")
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
    id: str = Field(..., description="Identifier within the dashboard: lower-case letters, digits, _ and -")
    title: str = Field("", max_length=200)
    grid: GridPosition

    @field_validator("id")
    @classmethod
    def _check_id(cls, panel_id: str) -> str:
        if not PANEL_ID_PATTERN.match(panel_id):
            raise ValueError("id must use only a-z, 0-9, _ and - (at most 40 characters)")
        return panel_id


class TimeseriesPanel(_Panel):
    """A time chart of its targets over the dashboard's time range."""

    type: Literal["timeseries"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=MAX_PANEL_TARGETS)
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

    type: Literal["stat"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=MAX_STAT_TARGETS)
    reduce: Reduce = "last"
    decimals: int | None = Field(None, ge=0, le=6, description="null: automatic")
    unit: str | None = Field(None, max_length=20, description="Shown after the number; null: the point's unit")
    thresholds: list[Threshold] = Field(default_factory=list, max_length=MAX_THRESHOLDS)
    show_sparkline: bool = True

    @field_validator("thresholds")
    @classmethod
    def _check_thresholds(cls, thresholds: list[Threshold]) -> list[Threshold]:
        return _sorted_thresholds(thresholds)


class GaugePanel(_Panel):
    """One target's reduced value on a dial between min and max."""

    type: Literal["gauge"]
    targets: list[DashboardTarget] = Field(..., min_length=1, max_length=1)
    reduce: Reduce = "last"
    min: float = 0
    max: float = 100
    decimals: int | None = Field(None, ge=0, le=6)
    unit: str | None = Field(None, max_length=20)
    thresholds: list[Threshold] = Field(default_factory=list, max_length=MAX_THRESHOLDS)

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

    type: Literal["latest_table"]
    targets: list[PointTarget] = Field(..., min_length=1, max_length=MAX_TABLE_TARGETS)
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


DashboardPanel = Annotated[
    TimeseriesPanel | StatPanel | GaugePanel | LatestTablePanel | AlarmsPanel | TextPanel,
    Field(discriminator="type"),
]
PanelType = Literal["timeseries", "stat", "gauge", "latest_table", "alarms", "text"]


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
    panels: list[DashboardPanel] = Field(default_factory=list, max_length=MAX_PANELS)

    @model_validator(mode="after")
    def _unique_panel_ids(self) -> Self:
        panel_ids = [panel.id for panel in self.panels]
        duplicates = sorted({panel_id for panel_id in panel_ids if panel_ids.count(panel_id) > 1})
        if duplicates:
            raise ValueError(f"panel ids must be unique: {', '.join(duplicates)}")
        return self
