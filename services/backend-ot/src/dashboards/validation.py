"""Checking a dashboard definition against its site: every point, device and site function it names
must exist there and fit where it is used. Pure: works on the site's context (the same one reports
are checked against: the site, its devices and points, the site functions its profile offers).

Used on save (a definition that doesn't fit is refused) and on read (what stopped fitting since,
e.g. a deleted point, is returned as the dashboard's problems, so the page can say so).

Problems name points and devices by name, so an engineer can tell what to fix. A point or device
that is gone is named from `all_devices` (the site's devices and points, deleted ones included)
when the caller passes it; without it, or after a permanent delete, only its id is left."""

from dataclasses import dataclass

from schemas.api_models import DevicePointResponse, DeviceWithPoints
from schemas.dashboards import (
    AlarmsPanel,
    DashboardDefinition,
    DashboardPanel,
    DashboardTarget,
    GaugePanel,
    LatestTablePanel,
    LoadForecastTarget,
    PointTarget,
    PvForecastTarget,
    SiteFunctionTarget,
    StatPanel,
    TextPanel,
    TimeseriesPanel,
)
from schemas.reports.internal import ReportSiteContext

# Point data types whose value is a set of bits (one bit can be a target).
BIT_DATA_TYPE_PREFIXES = ("bitfield", "status_word")


def definition_problems(
    definition: DashboardDefinition,
    context: ReportSiteContext,
    all_devices: list[DeviceWithPoints] | None = None,
) -> list[str]:
    """Every problem with the definition on this site, each prefixed with its panel id; empty if
    every panel can show its data. `all_devices` (the site's devices and points, deleted ones
    included) only names what was deleted; it never makes a deleted point fit."""
    site = _Site(context, all_devices or [])
    problems: list[str] = []
    for panel in definition.panels:
        problems += [f"{panel.id}: {problem}" for problem in _panel_problems(panel, site)]
    return problems


@dataclass(frozen=True)
class _Site:
    context: ReportSiteContext
    all_devices: list[DeviceWithPoints]

    def missing_device(self, device_id: int) -> str:
        """Why a device that is not on the site anymore can't be used."""
        device = next(
            (device for device in self.all_devices if device.device_id == device_id), None
        )
        if device is None:
            return f"device {device_id} is not on this site"
        return f'device "{device.name}" was deleted'

    def missing_point(self, point_id: int) -> str:
        """Why a point that is not on the site anymore can't be used."""
        for device in self.all_devices:
            point = _find_point(device, point_id)
            if point is None:
                continue
            if self.context.find_device(device.device_id) is None:
                return f'point "{point.name}": its device "{device.name}" was deleted'
            return f'point "{point.name}" on "{device.name}" was deleted'
        return f"point {point_id} is not on this site"


def _find_point(device: DeviceWithPoints, point_id: int) -> DevicePointResponse | None:
    points = device.points.standardized + device.points.native + device.points.virtual
    return next((point for point in points if point.id == point_id), None)


def _panel_problems(panel: DashboardPanel, site: _Site) -> list[str]:
    match panel:
        case (
            TimeseriesPanel(targets=targets)
            | StatPanel(targets=targets)
            | GaugePanel(targets=targets)
        ):
            return [problem for target in targets for problem in _target_problems(target, site)]
        case LatestTablePanel(targets=targets):
            return [problem for target in targets for problem in _point_problems(target, site)]
        case AlarmsPanel(device_ids=device_ids):
            return [
                site.missing_device(device_id)
                for device_id in device_ids
                if site.context.find_device(device_id) is None
            ]
        case TextPanel():
            return []
    return [f"unknown panel type {panel!r}"]


def _target_problems(target: DashboardTarget, site: _Site) -> list[str]:
    match target:
        case PointTarget():
            return _point_problems(target, site)
        case SiteFunctionTarget():
            return _function_problems(target, site)
        case PvForecastTarget(device_id=device_id) if device_id is not None:
            return (
                []
                if site.context.find_device(device_id) is not None
                else [site.missing_device(device_id)]
            )
        case PvForecastTarget() | LoadForecastTarget():
            return []  # intelli-gateway owns the forecasts; a variable it doesn't have shows no data
    return [f"unknown target {target!r}"]


def _point_problems(target: PointTarget, site: _Site) -> list[str]:
    found = site.context.find_point(target.point_id)
    if found is None:
        return [site.missing_point(target.point_id)]
    point, _device = found
    if target.bit is not None and not point.data_type.startswith(BIT_DATA_TYPE_PREFIXES):
        return [f'point "{point.name}" ({point.data_type}) has no bits: remove bit']
    return []


def _function_problems(target: SiteFunctionTarget, site: _Site) -> list[str]:
    function = site.context.find_function(target.function)
    if function is None:
        return [f"site function '{target.function}' is not offered by this site"]
    if function.output != "series":
        return [f"site function '{target.function}' returns no series"]
    if function.kind != "device":
        return (
            [f"site function '{target.function}' is site-wide: remove device_id"]
            if target.device_id is not None
            else []
        )
    if target.device_id is None:
        return [f"site function '{target.function}' is a device function: give a device_id"]
    device = site.context.find_device(target.device_id)
    if device is None:
        return [site.missing_device(target.device_id)]
    if function.device_types and device.type not in function.device_types:
        return [
            f"site function '{target.function}' does not apply to device \"{device.name}\" ({device.type})"
        ]
    return []
