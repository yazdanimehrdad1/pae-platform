"""The powerflow dev seed is built from, and agrees with, powerflow's published contracts.

Invariant guarded: every point-standard device of a powerflow default site
(`contracts/powerflow/sites.json`) becomes one seeded device that reads powerflow's Modbus
server directly (host powerflow, port 502, unit 1, zero-based), and every demo register
(`contracts/modbus/powerflow.registers.json`, demo: true; at most 15 per device) becomes one NATIVE
point at base + offset with the contract's type and labels, its scale and unit converted to
engineering units (kW, kvar, kVA, kWh, kV; others as published); other registers are not seeded,
and a device whose demo registers aren't valid (too many, unserved, an enum or bitfield without
labels, bits outside the type, no unit or scale) stops the seed. The site's single line diagram validates and links only points the seed creates.
Its standardized point links (load, BESS, PV, meters) join a template point to a served register
of the same device, with a scale that converts the register's stored unit.
Each point records exactly when the point standard labels its register record = yes (every demo
point does).
Every PV device gets a PV array config with the contract's DC/AC ratings, and the site has a
location (coordinates with elevation) so it can be forecast. The
committed contracts are read as static fixtures (no DB/network).
"""

import math
from typing import get_args

import pytest
from seed_db.powerflow_seed import (
    DASHBOARD_SITES,
    DEVICE_TYPES,
    KILO_UNITS,
    MAX_DEMO_POINTS,
    POWERFLOW_HOST,
    PROFILE_BY_SITE,
    REGISTERS_CONTRACT,
    SITES_CONTRACT,
    build_seed,
    default_contract_path,
    device_name,
    engineering_unit,
    load_registers,
    load_sites,
    site_display_name,
    status_codes,
    validate_device_registers,
)

from constants.sites import POWER_UNIT_TO_KW_FACTOR
from helpers.device_points.address_overlap import NativePointRange, validate_no_register_overlap
from helpers.device_points.device_standardized_points import generate_standardized_points
from schemas.api_models import SiteSld
from schemas.api_models.types import register_size
from schemas.dashboards import PanelType, SiteFunctionTarget, TextPanel
from schemas.tests_models import (
    PowerflowRegister,
    PowerflowRegistersContract,
    PowerflowSitesContract,
    SeedDashboard,
    SeedData,
    SeedPointLink,
)
from site_profiles.profile_registry import SITE_PROFILES_BY_KEY

SITE = "2bess_1pv"


def converts_power_unit(source_unit: str | None, unit: str | None, scale_factor: float) -> bool:
    """Whether the scale turns a power source's unit into the link's (W -> kW: 0.001). The API lets the
    user pick any scale, so only the seed holds itself to this; other quantities always pass."""
    if source_unit not in POWER_UNIT_TO_KW_FACTOR or unit not in POWER_UNIT_TO_KW_FACTOR:
        return True
    return math.isclose(scale_factor, POWER_UNIT_TO_KW_FACTOR[source_unit] / POWER_UNIT_TO_KW_FACTOR[unit])


@pytest.fixture(scope="module")
def registers() -> PowerflowRegistersContract:
    return load_registers(default_contract_path(REGISTERS_CONTRACT))


@pytest.fixture(scope="module")
def sites() -> PowerflowSitesContract:
    return load_sites(default_contract_path(SITES_CONTRACT))


@pytest.fixture(scope="module")
def seed(registers: PowerflowRegistersContract, sites: PowerflowSitesContract) -> SeedData:
    return build_seed(SITE, registers, sites)


def build_sld(seed: SeedData) -> tuple[SiteSld, dict[str, set[str]]]:
    """The seed's SLD with fake ids, and which point names each device's link uses."""
    device_ids = {device.device.name: index + 1 for index, device in enumerate(seed.devices)}
    used: dict[str, set[str]] = {}

    def point_id(device: str, point: str) -> int:
        used.setdefault(device, set()).add(point)
        return hash((device, point)) % 100_000

    (sld,) = seed.site_slds(point_id, lambda device: device_ids[device]).values()
    return sld, used


class TestSite:
    def test_one_site_with_its_profile(self, seed: SeedData) -> None:
        (site,) = seed.sites
        assert site.name == "Powerflow 2BESS 1PV" == site_display_name(SITE)
        assert site.profile == "powerflow_2bess_1pv"
        assert site.capacity == "5 MW / 20 MWh BESS + 5 MWac PV"

    def test_a_site_not_in_the_profile_map_has_no_profile(self, registers, sites) -> None:
        (site,) = build_seed("1bess_1pv", registers, sites).sites
        assert site.profile is None

    def test_the_profile_map_names_registered_profiles(self) -> None:
        assert set(PROFILE_BY_SITE.values()) <= set(SITE_PROFILES_BY_KEY)

    def test_unknown_site_is_refused(self, registers, sites) -> None:
        with pytest.raises(ValueError, match="no default site"):
            build_seed("nope", registers, sites)


class TestDevices:
    def test_one_device_per_point_standard_device(self, seed: SeedData, sites) -> None:
        names = [device.device.name for device in seed.devices]
        assert names == [device_name(SITE, device) for device in sites.sites[SITE].devices]
        assert names == [
            "2bess_1pv-plant_controller", "2bess_1pv-bess1", "2bess_1pv-bess2", "2bess_1pv-pv1",
            "2bess_1pv-load1", "2bess_1pv-poi_meter", "2bess_1pv-m_bess1", "2bess_1pv-m_bess2",
            "2bess_1pv-m_pv1",
        ]

    def test_devices_read_powerflow_directly(self, seed: SeedData, registers, sites) -> None:
        kinds = {device_name(SITE, ref): ref.kind for ref in sites.sites[SITE].devices}
        for seeded in seed.devices:
            device = seeded.device
            assert device.host == POWERFLOW_HOST and device.port == registers.port == 502
            assert device.server_address == registers.unit_id == 1
            assert device.read_from_aggregator is False
            assert device.modbus_address_mode == "zero_based"
            assert device.type == DEVICE_TYPES[kinds[device.name]]


class TestPoints:
    def test_every_demo_register_is_one_point_at_base_plus_offset(
        self, seed: SeedData, registers, sites
    ) -> None:
        for ref in sites.sites[SITE].devices:
            served = [register for register in registers.device_types[ref.kind].registers if register.demo]
            points = seed.device_points[device_name(SITE, ref)]
            assert [point.name for point in points] == [register.point for register in served]
            for point, register in zip(points, served, strict=True):
                assert point.address == ref.base + register.offset
                assert point.data_type == register.data_type
                assert point.size == register_size(register.data_type) == register.width
                assert (point.scale_factor, point.unit) == engineering_unit(register)
                assert point.enum_detail == register.enum_detail
                assert point.bitfield_detail == register.bitfield_detail
                assert point.poll_kind == "holding" and point.word_order == "msw_first"

    def test_other_registers_are_not_seeded(self, seed: SeedData, registers) -> None:
        others = {register.point for register in registers.device_types["bess"].registers if not register.demo}
        seeded = {point.name for point in seed.device_points["2bess_1pv-bess1"]}
        assert {"TotWhInj", "LLV", "TmpCab"} <= others and not others & seeded

    def test_no_points_overlap_on_a_device(self, seed: SeedData) -> None:
        for points in seed.device_points.values():
            validate_no_register_overlap(
                [
                    NativePointRange(
                        name=point.name, poll_kind=point.poll_kind or "holding",
                        address=point.address or 0, size=point.size,
                    )
                    for point in points
                ]
            )

    def test_engineering_units(self, seed: SeedData) -> None:
        """One raw count of a power/energy register is 1 kW/kvar/kVA/kWh; voltages read in kV."""
        bess = {point.name: point for point in seed.device_points["2bess_1pv-bess1"]}
        meter = {point.name: point for point in seed.device_points["2bess_1pv-poi_meter"]}
        assert (bess["W"].unit, bess["W"].scale_factor) == ("kW", 1.0)
        assert (bess["Var"].unit, bess["Var"].scale_factor) == ("kvar", 1.0)
        assert (meter["VA"].unit, meter["VA"].scale_factor) == ("kVA", 1.0)
        assert (bess["VL1L2"].unit, bess["VL1L2"].scale_factor) == ("kV", 0.0001)  # 0.1 V counts
        assert (meter["PhVphAB"].unit, meter["PhVphAB"].scale_factor) == ("kV", 0.001)  # 1 V counts
        assert (bess["AL1"].unit, bess["AL1"].scale_factor) == ("A", 1.0)
        assert (bess["Hz"].unit, bess["Hz"].scale_factor, bess["SoC"].unit) == ("Hz", 0.01, "%")
        assert (bess["PF"].unit, bess["PF"].scale_factor) == (None, 0.001)

    def test_no_si_power_energy_or_voltage_units_remain(self, seed: SeedData) -> None:
        units = {point.unit for points in seed.device_points.values() for point in points}
        assert not units & set(KILO_UNITS)

    def test_classes(self, seed: SeedData) -> None:
        points = {point.name: point for point in seed.device_points["2bess_1pv-bess1"]}
        assert points["W"].point_class == "ANALOG"
        assert points["InvSt"].point_class == "BINARY"
        assert points["Alrm"].point_class == "ALARM" and points["Alrm"].severity == "LOW"


class TestSld:
    def test_validates_and_links_only_seeded_points(self, seed: SeedData) -> None:
        sld, used = build_sld(seed)
        SiteSld.model_validate(sld.model_dump())
        for device, point_names in used.items():
            seeded = {point.name for point in seed.device_points[device]}
            assert point_names <= seeded, device

    def test_meters_and_assets_are_linked(self, seed: SeedData) -> None:
        sld, used = build_sld(seed)
        linked = {node.id: node for node in sld.nodes if node.device is not None}
        assert set(linked) == {"poi_meter", "meter_m_bess1", "meter_m_bess2", "meter_m_pv1",
                               "bess1", "bess2", "pv1"}
        assert set(linked["poi_meter"].device.points) == {"vab", "vbc", "vca", "ia", "ib", "ic", "in"}
        assert set(linked["bess1"].device.points) == {"soc", "power", "mode"}
        assert used["2bess_1pv-bess1"] == {"SoC", "W", "InvSt"}

    def test_topology(self, seed: SeedData) -> None:
        sld, _ = build_sld(seed)
        types = {node.id: node.type for node in sld.nodes}
        assert types["utility"] == "grid" and types["poi"] == "poi"
        assert {types[f"tx_{asset}"] for asset in ("bess1", "bess2", "pv1")} == {"transformer"}
        assert types["load1"] == "load" and "tx_load1" not in types  # load1: on the POI bus
        assert {bus.id for bus in sld.buses} == {"poi_bus", "bus_mv1"}


@pytest.mark.parametrize("site", ["1bess_1pv", "2bess_1pv", "3bess_2pv"])
def test_every_default_site_builds(site: str, registers, sites) -> None:
    seed = build_seed(site, registers, sites)
    assert len(seed.devices) == len(sites.sites[site].devices)
    (sld,) = seed.site_slds(lambda _device, _point: 1, lambda _device: 1).values()
    assert sld.nodes


class TestPvArrays:
    def test_every_pv_device_has_its_contract_ratings(self, seed: SeedData, sites) -> None:
        site = sites.sites[SITE]
        pv_devices = [device for device in site.devices if device.kind == "pv"]
        assert pv_devices
        assert set(seed.pv_arrays) == {device_name(SITE, device) for device in pv_devices}
        pv_by_id = {pv.id: pv for pv in site.pv}
        for device in pv_devices:
            config = seed.pv_arrays[device_name(SITE, device)]
            assert config.dc_capacity_kw == pv_by_id[device.asset_id].dc_kwp
            assert config.ac_capacity_kw == pv_by_id[device.asset_id].p_max_kw

    def test_pv_arrays_belong_to_pv_devices(self, seed: SeedData) -> None:
        types = {seed_device.device.name: seed_device.device.type for seed_device in seed.devices}
        assert all(types[name] == "PV" for name in seed.pv_arrays)

    def test_site_has_a_location(self, seed: SeedData) -> None:
        (site,) = seed.sites
        assert site.coordinates is not None and site.coordinates.elevation_m is not None
        assert site.timezone != "UTC"


def resolve_links(seed: SeedData) -> list[tuple[SeedPointLink, tuple[str, str]]]:
    """Each link with its source as (device name, point name), resolved through fake ids."""
    names: dict[int, tuple[str, str]] = {}

    def point_id(device: str, point: str) -> int:
        names[len(names) + 1] = (device, point)
        return len(names)

    return [(link, names[link.link.source_point_id]) for link in seed.point_links(point_id)]


class TestPointLinks:
    def test_load_bess_pv_and_meters_are_linked(self, seed: SeedData) -> None:
        assert sorted((link.device_name, link.point_name, source) for link, (_, source) in resolve_links(seed)) == sorted([
            ("2bess_1pv-load1", "IED_ACTIVE_POWER", "W"),
            ("2bess_1pv-bess1", "BESS_ACTIVE_POWER", "W"),
            ("2bess_1pv-bess1", "BESS_STATE_OF_CHARGE", "SoC"),
            ("2bess_1pv-bess2", "BESS_ACTIVE_POWER", "W"),
            ("2bess_1pv-bess2", "BESS_STATE_OF_CHARGE", "SoC"),
            ("2bess_1pv-pv1", "PV_ACTIVE_POWER", "W"),
            ("2bess_1pv-poi_meter", "METER_ACTIVE_POWER", "W"),
            ("2bess_1pv-poi_meter", "METER_REACTIVE_POWER", "VAR"),
            ("2bess_1pv-m_bess1", "METER_ACTIVE_POWER", "W"),
            ("2bess_1pv-m_bess2", "METER_ACTIVE_POWER", "W"),
            ("2bess_1pv-m_pv1", "METER_ACTIVE_POWER", "W"),
        ])

    def test_each_link_joins_a_template_point_to_a_served_register_of_its_device(self, seed: SeedData) -> None:
        types = {device.device.name: device.device.type for device in seed.devices}
        native = {(name, point.name): point for name, points in seed.device_points.items() for point in points}
        for link, (source_device, source_name) in resolve_links(seed):
            template = {point.name for point in generate_standardized_points(types[link.device_name], 1, 1)}
            assert link.point_name in template, link
            assert source_device == link.device_name, link
            source = native[(source_device, source_name)]
            assert converts_power_unit(source.unit, link.link.unit, link.link.scale_factor), link


class TestNotRecordedPoints:
    def test_each_point_records_as_its_register_is_labelled(self, seed: SeedData, registers, sites) -> None:
        for ref in sites.sites[SITE].devices:
            labelled = {register.point: register.record for register in registers.device_types[ref.kind].registers}
            for point in seed.device_points[device_name(SITE, ref)]:
                assert point.record_enabled == labelled[point.name], (ref.asset_id, point.name)

    def test_every_demo_point_records(self, seed: SeedData) -> None:
        assert all(point.record_enabled for points in seed.device_points.values() for point in points)

    def test_no_sld_role_or_link_source_is_unrecorded(self, seed: SeedData) -> None:
        unrecorded = {
            (device, point.name) for device, points in seed.device_points.items() for point in points if not point.record_enabled
        }
        _, sld_points = build_sld(seed)
        read = {(device, point) for device, points in sld_points.items() for point in points}
        read |= {source for _, source in resolve_links(seed)}
        assert not read & unrecorded, sorted(read & unrecorded)


DEMO_POINTS = {
    "2bess_1pv-plant_controller": [
        "SiteW", "SiteVar", "SitePF", "SiteHz", "SiteV", "WLoss", "PvW", "PvWAvail", "BessW", "BessSoC",
        "BessWAvailDisCha", "BessWAvailCha", "NInvFlt", "GridMode", "Alrm",
    ],
    "2bess_1pv-bess1": [
        "W", "Var", "PF", "Hz", "AL1", "AL2", "AL3", "VL1L2", "VL2L3", "VL3L1", "InvSt", "Alrm", "SoC",
        "ChaSt", "Evt1",
    ],
    "2bess_1pv-pv1": [
        "W", "Var", "PF", "Hz", "AL1", "AL2", "AL3", "VL1L2", "VL2L3", "VL3L1", "InvSt", "ConnSt", "Alrm",
        "ThrotSrc", "WAvail",
    ],
    "2bess_1pv-load1": ["W", "VAR", "VA", "PF", "PPV", "A", "SupplySt", "Alrm"],
    "2bess_1pv-poi_meter": [
        "AphA", "AphB", "AphC", "AN", "PhVphAB", "PhVphBC", "PhVphCA", "Hz", "W", "VAR", "VA", "PF", "Evt",
    ],
}


def register(**fields: object) -> PowerflowRegister:
    defaults: dict[str, object] = {
        "offset": 0, "point": "X", "label": "X", "qty": "p_total", "tier": "M", "record": True,
        "data_type": "int16", "width": 1, "signed": True, "scale": 1000.0, "unit": "W",
        "powerflow_server": "yes", "enum_detail": None, "bitfield_detail": None, "demo": True,
    }
    return PowerflowRegister.model_validate(defaults | fields)


class TestDemoPoints:
    @pytest.mark.parametrize("device", sorted(DEMO_POINTS))
    def test_each_device_polls_exactly_its_demo_points(self, seed: SeedData, device: str) -> None:
        names = [point.name for point in seed.device_points[device]]
        assert sorted(names) == sorted(DEMO_POINTS[device])
        assert len(names) <= MAX_DEMO_POINTS

    @pytest.mark.parametrize("site", ["1bess_1pv", "2bess_1pv", "3bess_2pv"])
    def test_no_device_has_more_than_15_points_or_an_energy_counter(self, site: str, registers, sites) -> None:
        for name, points in build_seed(site, registers, sites).device_points.items():
            assert 0 < len(points) <= MAX_DEMO_POINTS, name
            assert not [point.name for point in points if (point.unit or "").endswith("h")], name

    def test_every_enum_and_bitfield_has_its_labels(self, seed: SeedData) -> None:
        for points in seed.device_points.values():
            for point in points:
                if point.data_type.startswith("enum"):
                    assert point.enum_detail and point.point_class == "BINARY", point.name
                if point.data_type.startswith("bitfield"):
                    assert point.bitfield_detail and point.point_class == "ALARM", point.name

    @pytest.mark.parametrize(
        ("bad", "problem"),
        [
            (register(data_type="enum16", unit="", scale=1.0), "enum without labels"),
            (register(data_type="bitfield16", unit="", scale=1.0), "bitfield without labels"),
            (register(data_type="bitfield16", unit="", scale=1.0, bitfield_detail={"16": "X"}), "outside its 16-bit"),
            (register(unit=""), "has no unit"),
            (register(scale=0.0), "has scale 0.0"),
            (register(powerflow_server="no"), "isn't served"),
        ],
    )
    def test_an_invalid_register_stops_the_seed(self, bad: PowerflowRegister, problem: str) -> None:
        with pytest.raises(ValueError, match=problem):
            validate_device_registers("dev", [bad])

    def test_a_power_factor_needs_no_unit_and_too_many_points_are_refused(self) -> None:
        validate_device_registers("dev", [register(qty="pf", unit="", scale=0.001)])
        with pytest.raises(ValueError, match="16 points"):
            validate_device_registers("dev", [register(point=f"P{n}") for n in range(16)])


@pytest.fixture(scope="module")
def dashboards(seed: SeedData) -> list[SeedDashboard]:
    """The seed's dashboards, with ids resolved only for the points and devices the seed creates
    (a name it doesn't create raises KeyError)."""
    point_ids = {
        (device, point.name): index
        for index, (device, point) in enumerate(
            (device, point) for device, points in seed.device_points.items() for point in points
        )
    }
    device_ids = {device.device.name: index for index, device in enumerate(seed.devices)}
    return seed.dashboards(lambda device, point: point_ids[(device, point)], lambda device: device_ids[device])


class TestDashboards:
    """The prebuilt dashboards name only points the seed creates, devices of the site and series
    functions its profile offers, so they fit the site (the seeder refuses one that doesn't)."""

    def test_six_dashboards_on_the_site(self, seed: SeedData, dashboards: list[SeedDashboard]) -> None:
        assert [dashboard.dashboard.name for dashboard in dashboards] == [
            "Site Overview", "BESS Fleet", "POI & Power Quality", "Daily Patterns", "Equipment Status",
            "Readings Log",
        ]
        assert {dashboard.site_name for dashboard in dashboards} == {seed.sites[0].name}

    def test_together_they_show_every_panel_type(self, dashboards: list[SeedDashboard]) -> None:
        used = {panel.type for dashboard in dashboards for panel in dashboard.dashboard.definition.panels}
        assert used == set(get_args(PanelType))

    def test_site_functions_are_series_the_profile_offers(self, dashboards: list[SeedDashboard]) -> None:
        profile = SITE_PROFILES_BY_KEY[PROFILE_BY_SITE[SITE]]
        series = {endpoint.name for endpoint in profile.endpoints if endpoint.output == "series" and endpoint.kind == "site"}
        named = {
            target.function
            for dashboard in dashboards
            for panel in dashboard.dashboard.definition.panels
            for target in getattr(panel, "targets", [])
            if isinstance(target, SiteFunctionTarget)
        }
        assert named and named <= series

    def test_panels_fit_the_grid_without_overlapping(self, dashboards: list[SeedDashboard]) -> None:
        for dashboard in dashboards:
            cells: set[tuple[int, int]] = set()
            for panel in dashboard.dashboard.definition.panels:
                grid = panel.grid
                area = {(x, y) for x in range(grid.x, grid.x + grid.w) for y in range(grid.y, grid.y + grid.h)}
                assert not cells & area, f"{dashboard.dashboard.name}: {panel.id} overlaps"
                cells |= area

    def test_each_explains_itself_in_a_text_panel(self, dashboards: list[SeedDashboard]) -> None:
        for dashboard in dashboards:
            assert any(isinstance(panel, TextPanel) and panel.body for panel in dashboard.dashboard.definition.panels)

    def test_status_codes_are_the_contracts_labels(self, registers) -> None:
        assert status_codes(registers, "load", "SupplySt") == "0 de energized · 1 energized"

    def test_other_sites_get_none(self, registers, sites) -> None:
        other = next(key for key in sites.sites if key not in DASHBOARD_SITES)
        data = build_seed(other, registers, sites)
        assert data.dashboards(lambda _device, _point: 1, lambda _device: 1) == []
