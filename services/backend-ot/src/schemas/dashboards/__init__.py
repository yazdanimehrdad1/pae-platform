"""Models of site dashboards (src/dashboards/): the definition the UI builds.

The API models are in schemas.dashboards.api (import it directly, like schemas.reports.api)."""

from schemas.dashboards.definition import (
    AlarmsPanel,
    DashboardDefinition,
    DashboardPanel,
    DashboardTarget,
    DashboardTime,
    GaugePanel,
    GridPosition,
    LatestTablePanel,
    LoadForecastTarget,
    PanelType,
    PointTarget,
    PvForecastTarget,
    SiteFunctionTarget,
    StatPanel,
    TextPanel,
    Threshold,
    TimeseriesPanel,
)

__all__ = [
    "AlarmsPanel",
    "DashboardDefinition",
    "DashboardPanel",
    "DashboardTarget",
    "DashboardTime",
    "GaugePanel",
    "GridPosition",
    "LatestTablePanel",
    "LoadForecastTarget",
    "PanelType",
    "PointTarget",
    "PvForecastTarget",
    "SiteFunctionTarget",
    "StatPanel",
    "TextPanel",
    "Threshold",
    "TimeseriesPanel",
]
