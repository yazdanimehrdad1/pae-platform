"""
Unit tests for dashboards.validation.

Guards the check that a dashboard fits its site: every point and device must be on it, a bit only
on a bitfield/status point, a site function must be offered by its profile and return series,
device functions need a device of a type they apply to (and site-wide ones refuse one), and every
problem names its panel. Points and devices are named by name; a deleted one is named from the
site's deleted devices and points when those are given, else by its id. Forecast variables are intelli-gateway's and are not checked here.
"""

from dashboards.validation import definition_problems
from schemas.dashboards import (
    AlarmsPanel,
    DashboardDefinition,
    GaugePanel,
    GridPosition,
    LatestTablePanel,
    LoadForecastTarget,
    PointTarget,
    PvForecastTarget,
    SiteFunctionTarget,
    StatPanel,
    TextPanel,
    TimeseriesPanel,
)
from unit.reports.report_fixtures import POWER, SOC, site_context
from unit.site_fixtures import make_device, make_point

GRID = GridPosition(x=0, y=0, w=12, h=8)
STATUS_WORD = make_point(13, 1, "status").model_copy(update={"data_type": "status_word"})


def dashboard(*panels) -> DashboardDefinition:
    return DashboardDefinition(panels=list(panels))


def point(point_id: int, bit: int | None = None) -> PointTarget:
    return PointTarget(kind="point", point_id=point_id, bit=bit)


def function(name: str, device_id: int | None = None) -> SiteFunctionTarget:
    return SiteFunctionTarget(kind="site_function", function=name, device_id=device_id)


class TestFittingDashboard:
    def test_every_panel_type_fits(self):
        definition = dashboard(
            TimeseriesPanel(
                type="timeseries",
                id="power",
                grid=GRID,
                targets=[
                    point(POWER.id),
                    function("site-poi-power"),
                    PvForecastTarget(kind="pv_forecast", variable="pv_ac_kw"),
                    PvForecastTarget(kind="pv_forecast", variable="pv_ac_kw", device_id=1),
                    LoadForecastTarget(kind="load_forecast", variable="load_kw"),
                ],
            ),
            StatPanel(type="stat", id="soc", grid=GRID, targets=[point(SOC.id)]),
            GaugePanel(type="gauge", id="soc-gauge", grid=GRID, targets=[point(SOC.id)]),
            LatestTablePanel(
                type="latest_table", id="table", grid=GRID, targets=[point(POWER.id), point(SOC.id)]
            ),
            AlarmsPanel(type="alarms", id="alarms", grid=GRID, device_ids=[1, 2]),
            TextPanel(type="text", id="notes", grid=GRID, body="# hello"),
        )
        assert definition_problems(definition, site_context()) == []

    def test_an_empty_dashboard_fits(self):
        assert definition_problems(dashboard(), site_context()) == []


class TestPointsAndDevices:
    def test_unknown_points_are_named_with_their_panel(self):
        definition = dashboard(
            TimeseriesPanel(
                type="timeseries", id="chart", grid=GRID, targets=[point(POWER.id), point(999)]
            ),
            LatestTablePanel(type="latest_table", id="table", grid=GRID, targets=[point(998)]),
        )
        assert definition_problems(definition, site_context()) == [
            "chart: point 999 is not on this site",
            "table: point 998 is not on this site",
        ]

    def test_a_bit_needs_a_bitfield_or_status_point(self):
        context = site_context(points=[POWER, STATUS_WORD])
        definition = dashboard(
            StatPanel(
                type="stat",
                id="bits",
                grid=GRID,
                targets=[point(STATUS_WORD.id, bit=3), point(POWER.id, bit=0)],
            ),
        )
        assert definition_problems(definition, context) == [
            'bits: point "active_power" (uint16) has no bits: remove bit'
        ]

    def test_unknown_devices_in_alarms_and_pv_forecast(self):
        definition = dashboard(
            AlarmsPanel(type="alarms", id="alarms", grid=GRID, device_ids=[1, 77]),
            TimeseriesPanel(
                type="timeseries",
                id="pv",
                grid=GRID,
                targets=[
                    PvForecastTarget(kind="pv_forecast", variable="pv_ac_kw", device_id=78),
                ],
            ),
        )
        assert definition_problems(definition, site_context()) == [
            "alarms: device 77 is not on this site",
            "pv: device 78 is not on this site",
        ]


class TestSiteFunctions:
    def check(self, *targets: SiteFunctionTarget) -> list[str]:
        definition = dashboard(
            TimeseriesPanel(type="timeseries", id="fn", grid=GRID, targets=list(targets))
        )
        return definition_problems(definition, site_context())

    def test_function_not_offered(self):
        assert self.check(function("site-unknown")) == [
            "fn: site function 'site-unknown' is not offered by this site"
        ]

    def test_function_without_series(self):
        assert self.check(function("site-energy-summary")) == [
            "fn: site function 'site-energy-summary' returns no series"
        ]

    def test_site_function_refuses_a_device(self):
        assert self.check(function("site-poi-power", device_id=1)) == [
            "fn: site function 'site-poi-power' is site-wide: remove device_id"
        ]


class TestDeletedPointsAndDevices:
    """`all_devices` is the site's devices and points, deleted ones included."""

    GONE_POINT = make_point(15, 1, "frequency")
    GONE_DEVICE = make_device(9, [make_point(91, 9, "meter_power")], device_type="METER")

    def all_devices(self):
        context = site_context()
        bess, inverter = context.devices
        bess_with_gone_point = bess.model_copy(
            update={
                "points": bess.points.model_copy(
                    update={"native": [*bess.points.native, self.GONE_POINT]}
                )
            }
        )
        return [bess_with_gone_point, inverter, self.GONE_DEVICE]

    def test_a_deleted_point_is_named_with_its_device(self):
        definition = dashboard(StatPanel(type="stat", id="hz", grid=GRID, targets=[point(15)]))
        assert definition_problems(definition, site_context(), self.all_devices()) == [
            'hz: point "frequency" on "device_1" was deleted'
        ]

    def test_a_point_of_a_deleted_device_names_the_device(self):
        definition = dashboard(
            LatestTablePanel(type="latest_table", id="table", grid=GRID, targets=[point(91)])
        )
        assert definition_problems(definition, site_context(), self.all_devices()) == [
            'table: point "meter_power": its device "device_9" was deleted'
        ]

    def test_a_deleted_device_is_named(self):
        definition = dashboard(
            AlarmsPanel(type="alarms", id="alarms", grid=GRID, device_ids=[1, 9])
        )
        assert definition_problems(definition, site_context(), self.all_devices()) == [
            'alarms: device "device_9" was deleted'
        ]

    def test_what_was_never_on_the_site_keeps_its_id(self):
        definition = dashboard(
            StatPanel(type="stat", id="x", grid=GRID, targets=[point(999)]),
            AlarmsPanel(type="alarms", id="alarms", grid=GRID, device_ids=[77]),
        )
        assert definition_problems(definition, site_context(), self.all_devices()) == [
            "x: point 999 is not on this site",
            "alarms: device 77 is not on this site",
        ]

    def test_a_deleted_point_never_fits(self):
        definition = dashboard(StatPanel(type="stat", id="hz", grid=GRID, targets=[point(15)]))
        assert definition_problems(definition, site_context(), self.all_devices()) != []
