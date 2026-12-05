"""Build a dev seed from one of powerflow's simulated sites, as if it were a real site.

powerflow publishes its default sites' topology (`contracts/powerflow/sites.json`) and the
register layout of its Modbus server (`contracts/modbus/powerflow.registers.json`), both
generated there by `make contract`. Seeding from those two files means backend-ot polls exactly
what powerflow serves, with nothing to keep in sync by hand. The services share only the files.

Mapping (one backend-ot device per point-standard device of the site):

    device kind             -> type: site RTAC (plant controller), bess BESS, pv PV,
                               load IED, poi_meter / feeder_meter METER
    powerflow Modbus server -> host "powerflow" (compose DNS), port 502, unit id 1, direct
                               reads (not the aggregator), zero-based addresses
    demo register           -> NATIVE point: address = device base + offset, the standard name,
    (demo: true, at most       data type, scale and unit in engineering units (W -> kW, var -> kvar,
    15 per device)             VA -> kVA, Wh -> kWh, V -> kV: scale / 1000), enum/bit labels, holding
                               table, big-endian msw-first. powerflow serves more registers (for EMS
                               work); a demo historian polls only these. Checked before seeding:
                               see validate_device_registers.
    topology                -> the site (its profile from PROFILE_BY_SITE) and its single line diagram
    report templates        -> prebuilt technical reports, for the sites in REPORT_TEMPLATE_SITES
                               (they use that site profile's functions)
    dashboards              -> six prebuilt dashboards (overview, BESS fleet, POI power quality, daily
                               patterns, equipment status, readings log; together every panel
                               type), for the sites in DASHBOARD_SITES; the first five get ranks
    standardized points     -> linked to the device's served register: active power to W (the
                               load's IED_ACTIVE_POWER too), a BESS's state of charge to SoC,
                               the POI meter's reactive power to VAR

The site is the shipped default; edits made to it in powerflow's database aren't seen.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from schemas.api_models import (
    Coordinates,
    Location,
    PvArrayConfigUpsertRequest,
    SiteCreateRequest,
    SiteSld,
    SldBus,
    SldConnection,
    SldDeviceLink,
    SldNode,
)
from schemas.api_models.requests import (
    DeviceCreateRequest,
    DevicePointCreateRequest,
    StandardizedPointLinkRequest,
)
from schemas.api_models.single_line_diagram import SldRole
from schemas.api_models.types import DeviceType, PointClass, register_size
from schemas.dashboards import (
    AlarmsPanel,
    BarGaugePanel,
    DashboardDefinition,
    DashboardPanel,
    DashboardTime,
    DataFreshnessPanel,
    GaugePanel,
    GridPosition,
    HeatmapPanel,
    HistogramPanel,
    LatestTablePanel,
    LoadForecastTarget,
    PointTarget,
    PvForecastTarget,
    SiteFunctionTarget,
    StateTimelinePanel,
    StatPanel,
    TablePanel,
    TextPanel,
    Threshold,
    TimeseriesPanel,
)
from schemas.dashboards.api import SiteDashboardCreateRequest
from schemas.reports import (
    AlarmEventsTableBlock,
    CalendarWindow,
    ChartBlock,
    ChartSeriesSource,
    KpiBlock,
    PointSeries,
    PointStat,
    PointStatKpi,
    PointStatsTableBlock,
    ReportDefinition,
    SiteFunctionKpi,
    SiteFunctionSeries,
    TextBlock,
)
from schemas.reports.api import ReportTemplateCreateRequest
from schemas.tests_models import (
    DeviceIdResolver,
    PointIdResolver,
    PowerflowRegister,
    PowerflowRegistersContract,
    PowerflowSite,
    PowerflowSitesContract,
    SeedDashboard,
    SeedData,
    SeedDevice,
    SeedPointLink,
    SeedReportTemplate,
)
from schemas.tests_models.powerflow_contract import (
    PowerflowBess,
    PowerflowCollector,
    PowerflowDeviceKind,
    PowerflowDeviceRef,
    PowerflowLoad,
    PowerflowPv,
)

REGISTERS_CONTRACT = ("modbus", "powerflow.registers.json")
SITES_CONTRACT = ("powerflow", "sites.json")

# Every site this seeds says so in its description: `--replace` deletes only such sites.
POWERFLOW_SITE_MARKER = "Simulated by powerflow"
# A demo historian polls at most this many points per device (powerflow marks them `demo`).
MAX_DEMO_POINTS = 15
# Numbers that have no unit on purpose: power factors (pf...) and counts (n_...).
UNITLESS_QTY_PREFIXES = ("pf", "n_")

# powerflow's Modbus server on the compose network (container port; 1502 on the dev host).
POWERFLOW_HOST = "powerflow"

DEVICE_TYPES: dict[PowerflowDeviceKind, DeviceType] = {
    "site": "RTAC",
    "met_station": "IED",
    "bess": "BESS",
    "pv": "PV",
    "load": "IED",
    "poi_meter": "METER",
    "feeder_meter": "METER",
}
# Device-name suffix for the kinds whose powerflow id isn't descriptive.
_NAME_BY_KIND: dict[PowerflowDeviceKind, str] = {
    "site": "plant_controller",
    "met_station": "met_station",
    "poi_meter": "poi_meter",
}
KIND_LABELS: dict[PowerflowDeviceKind, str] = {
    "site": "plant controller",
    "met_station": "met station",
    "bess": "BESS",
    "pv": "PV inverter",
    "load": "load",
    "poi_meter": "POI meter",
    "feeder_meter": "feeder meter",
}
# powerflow sites have no real location. The PV forecast needs one, so every simulated site sits
# at the same sunny dev location, and every PV array gets the same plausible fixed-tilt layout.
DEV_SITE_COORDINATES = Coordinates(lat=33.45, lng=-112.07, elevation_m=331.0)  # Phoenix, AZ
# The dev sites keep Pacific time (the user's choice), though the coordinates are in Phoenix.
DEV_SITE_TIMEZONE = "America/Los_Angeles"
DEV_PV_TILT_DEG = 25.0
DEV_PV_AZIMUTH_DEG = 180.0  # south
DEV_PV_SYSTEM_LOSS_PCT = 14.0
DEV_PV_TEMP_COEFFICIENT_PCT_PER_C = -0.35

# powerflow's SI register units -> the platform's engineering units (value / KILO).
KILO = 1000.0
KILO_UNITS: dict[str, str] = {
    "W": "kW", "var": "kvar", "VA": "kVA",
    "Wh": "kWh", "varh": "kvarh", "VAh": "kVAh",
    "V": "kV",
}

AssetKind = Literal["bess", "pv", "load"]
METER_ROLES: dict[SldRole, str] = {
    "vab": "PhVphAB", "vbc": "PhVphBC", "vca": "PhVphCA",
    "ia": "AphA", "ib": "AphB", "ic": "AphC", "in": "AN",
}
BESS_ROLES: dict[SldRole, str] = {"soc": "SoC", "power": "W", "mode": "InvSt"}
PV_ROLES: dict[SldRole, str] = {"power": "W"}
ASSET_ROLES: dict[AssetKind, dict[SldRole, str]] = {"bess": BESS_ROLES, "pv": PV_ROLES}

# Each device kind's STANDARDIZED point -> (its served register, the standardized unit). The
# registers are stored in kW / % already (see engineering_unit), so they scale by 1.
POINT_LINKS: dict[PowerflowDeviceKind, dict[str, tuple[str, str]]] = {
    "load": {"IED_ACTIVE_POWER": ("W", "kW")},
    "bess": {"BESS_ACTIVE_POWER": ("W", "kW"), "BESS_STATE_OF_CHARGE": ("SoC", "%")},
    "pv": {"PV_ACTIVE_POWER": ("W", "kW")},
    "poi_meter": {"METER_ACTIVE_POWER": ("W", "kW"), "METER_REACTIVE_POWER": ("VAR", "kvar")},
    "feeder_meter": {"METER_ACTIVE_POWER": ("W", "kW")},
}


# The site profile (site_profiles/profile_registry.py) a seeded site gets; a site not listed has none.
PROFILE_BY_SITE: dict[str, str] = {"2bess_1pv": "powerflow_2bess_1pv"}
# The sites that get prebuilt report templates (build_report_templates): their templates use the
# site profile's functions, so a site needs that profile.
REPORT_TEMPLATE_SITES: frozenset[str] = frozenset({"2bess_1pv"})
# The sites that get prebuilt dashboards (build_dashboards); they use the profile's functions too.
DASHBOARD_SITES: frozenset[str] = frozenset({"2bess_1pv"})


def default_contract_path(parts: tuple[str, str]) -> Path:
    """Where the seeder finds a powerflow contract: next to this file (copied in by
    `make seed-db-powerflow`), else the monorepo's `contracts/` (on the host)."""
    here = Path(__file__).resolve()
    sibling = here.parent / parts[1]
    if sibling.exists():
        return sibling
    if len(here.parents) > 4:
        repo_contract = here.parents[4] / "contracts" / parts[0] / parts[1]
        if repo_contract.exists():
            return repo_contract
    raise FileNotFoundError(
        f"{parts[1]} not found next to {here.name} or in the monorepo contracts/ directory; "
        "generate it with `make -C services/powerflow contract`"
    )


def load_registers(path: Path) -> PowerflowRegistersContract:
    return PowerflowRegistersContract.model_validate_json(path.read_bytes())


def load_sites(path: Path) -> PowerflowSitesContract:
    return PowerflowSitesContract.model_validate_json(path.read_bytes())


def site_display_name(site_key: str) -> str:
    """"2bess_1pv" -> "Powerflow 2BESS 1PV"."""
    return "Powerflow " + " ".join(part.upper() for part in site_key.split("_"))


def device_name(site_key: str, device: PowerflowDeviceRef) -> str:
    return f"{site_key}-{_NAME_BY_KIND.get(device.kind, device.asset_id)}"


def point_class(register: PowerflowRegister) -> PointClass:
    if register.data_type.startswith("bitfield"):
        return "ALARM"
    if register.data_type.startswith("enum"):
        return "BINARY"
    return "ANALOG"


def engineering_unit(register: PowerflowRegister) -> tuple[float, str | None]:
    """The register's scale and unit in the platform's engineering units (kW, kvar, kVA, kWh,
    kvarh, kVAh, kV; everything else as published). powerflow publishes SI (W, var, V, ...)."""
    if register.unit in KILO_UNITS:
        return round(register.scale / KILO, 12), KILO_UNITS[register.unit]
    return register.scale, register.unit or None


def validate_device_registers(device: str, registers: list[PowerflowRegister]) -> None:
    """A device's demo registers are pollable and self-describing; raises ValueError (nothing is
    seeded) if not: at most MAX_DEMO_POINTS, each served, an enum or bitfield with its labels (bits
    that fit the type), a number with a scale > 0 and a unit unless it is dimensionless."""
    problems: list[str] = []
    if not 0 < len(registers) <= MAX_DEMO_POINTS:
        problems.append(f"{len(registers)} points (1 to {MAX_DEMO_POINTS} allowed)")
    for register in registers:
        name = register.point
        if register.powerflow_server == "no":
            problems.append(f"{name} isn't served (it would read 0)")
        if register.data_type.startswith("enum"):
            if not register.enum_detail:
                problems.append(f"{name} is an enum without labels")
        elif register.data_type.startswith("bitfield"):
            bits = 16 * register_size(register.data_type)
            if not register.bitfield_detail:
                problems.append(f"{name} is a bitfield without labels")
            elif not all(key.isdigit() and int(key) < bits for key in register.bitfield_detail):
                problems.append(f"{name} has bits outside its {bits}-bit type")
        else:
            if register.scale <= 0:
                problems.append(f"{name} has scale {register.scale}")
            if not register.unit and not register.qty.startswith(UNITLESS_QTY_PREFIXES):
                problems.append(f"{name} has no unit")
    if problems:
        raise ValueError(f"{device}: invalid powerflow registers: " + "; ".join(problems))


def build_point(register: PowerflowRegister, base: int) -> DevicePointCreateRequest:
    point_kind = point_class(register)
    scale_factor, unit = engineering_unit(register)
    return DevicePointCreateRequest(
        address=base + register.offset,
        name=register.point,
        poll_kind="holding",
        data_type=register.data_type,
        size=register_size(register.data_type),
        scale_factor=scale_factor,
        unit=unit,
        byte_order="big-endian",
        word_order="msw_first",
        enum_detail=register.enum_detail,
        bitfield_detail=register.bitfield_detail,
        point_class=point_kind,
        severity="LOW" if point_kind == "ALARM" else None,
        # The point standard labels which points are worth storing (its `record` column).
        record_enabled=register.record,
    )


def build_point_links(site_key: str, site: PowerflowSite, point_id: PointIdResolver) -> list[SeedPointLink]:
    """The site's standardized point links, one per POINT_LINKS entry of each device."""
    return [
        SeedPointLink(
            device_name=device_name(site_key, device),
            point_name=point,
            link=StandardizedPointLinkRequest(
                source_point_id=point_id(device_name(site_key, device), source), unit=unit, scale_factor=1.0
            ),
        )
        for device in site.devices
        for point, (source, unit) in POINT_LINKS.get(device.kind, {}).items()
    ]


def _capacity(site: PowerflowSite) -> str:
    bess_mw = sum(bess.p_discharge_max_kw for bess in site.bess) / 1000
    bess_mwh = sum(bess.capacity_kwh for bess in site.bess) / 1000
    pv_mw = sum(pv.p_max_kw for pv in site.pv) / 1000
    parts = []
    if site.bess:
        parts.append(f"{bess_mw:g} MW / {bess_mwh:g} MWh BESS")
    if site.pv:
        parts.append(f"{pv_mw:g} MWac PV")
    return " + ".join(parts) or "n/a"


def build_site(site_key: str, site: PowerflowSite) -> SiteCreateRequest:
    return SiteCreateRequest(
        client_id="powerflow-sim",
        name=site_display_name(site_key),
        location=Location(street="Simulated (powerflow)", city="n/a", state="n/a", zip_code=0),
        operator="PAE (simulated)",
        capacity=_capacity(site),
        description=(
            f"{site.display_name}. {POWERFLOW_SITE_MARKER} (site {site_key}); seeded from "
            "contracts/powerflow/sites.json and contracts/modbus/powerflow.registers.json"
        ),
        coordinates=DEV_SITE_COORDINATES,
        profile=PROFILE_BY_SITE.get(site_key),
        timezone=DEV_SITE_TIMEZONE,
    )


def build_pv_array(pv: PowerflowPv) -> PvArrayConfigUpsertRequest:
    """The PV array of a simulated PV inverter: its DC and AC ratings, dev-default orientation."""
    return PvArrayConfigUpsertRequest(
        tilt_deg=DEV_PV_TILT_DEG,
        azimuth_deg=DEV_PV_AZIMUTH_DEG,
        dc_capacity_kw=pv.dc_kwp,
        ac_capacity_kw=pv.p_max_kw,
        system_loss_pct=DEV_PV_SYSTEM_LOSS_PCT,
        temp_coefficient_pct_per_c=DEV_PV_TEMP_COEFFICIENT_PCT_PER_C,
    )


def build_device(site_key: str, device: PowerflowDeviceRef, registers: PowerflowRegistersContract,
                 site_name: str) -> SeedDevice:
    return SeedDevice(
        site_name=site_name,
        device=DeviceCreateRequest(
            name=device_name(site_key, device),
            type=DEVICE_TYPES[device.kind],
            protocol="Modbus",
            vendor="powerflow (simulated)",
            model=device.kind,
            host=POWERFLOW_HOST,
            port=registers.port,
            timeout=5.0,
            server_address=registers.unit_id,
            description=(
                f"Simulated {KIND_LABELS[device.kind]} {device.asset_id} of powerflow site "
                f"{site_key}; Modbus registers {device.base}..{device.base + registers.chunk_registers - 1}"
            ),
            poll_enabled=True,
            read_from_aggregator=False,
            modbus_address_mode="zero_based",
        ),
    )


def _kv(value: float) -> str:
    return f"{value:g} kV"


def _transformer_rating(s_rated_kva: float, vn_hv_kv: float, vn_lv_kv: float) -> str:
    return f"{s_rated_kva / 1000:g} MVA {vn_hv_kv:g}/{vn_lv_kv:g} kV"


def build_sld(site_key: str, site: PowerflowSite, point_id: PointIdResolver,
              device_id: DeviceIdResolver) -> SiteSld:
    """The site's single line diagram, top to bottom the way powerflow builds its network:
    utility, POI (line), POI meter and breaker, POI bus (and loads on it), each collector's tie
    and bus, then per asset its feeder meter, breaker, step-up transformer and the asset."""
    devices = {(device.kind, device.asset_id): device for device in site.devices}
    meters_by_asset = {meter.asset: meter for meter in site.meters}

    def link(kind: PowerflowDeviceKind, asset_id: str, roles: dict[SldRole, str]) -> SldDeviceLink:
        name = device_name(site_key, devices[(kind, asset_id)])
        return SldDeviceLink(
            device_id=device_id(name),
            points={role: point_id(name, point) for role, point in roles.items()},
        )

    nodes: list[SldNode] = []
    buses: list[SldBus] = []
    connections: list[SldConnection] = []

    def connect(*chain: str) -> None:
        connections.extend(SldConnection(from_id=a, to_id=b) for a, b in zip(chain, chain[1:], strict=False))

    poi_loads = [load for load in site.loads if load.bus == "poi"]
    groups: list[tuple[PowerflowCollector, list[tuple[AssetKind, PowerflowBess | PowerflowPv | PowerflowLoad]]]] = [
        (
            collector,
            [("bess", item) for item in site.bess if item.collector == collector.id]
            + [("pv", item) for item in site.pv if item.collector == collector.id]
            + [("load", item) for item in site.loads if item.bus == collector.id],
        )
        for collector in site.collectors
    ]
    columns = len(poi_loads) + sum(max(len(assets), 1) for _, assets in groups)
    centre = (columns - 1) / 2
    grid_kv = _kv(site.grid.vn_kv)

    nodes.append(SldNode(id="utility", type="grid", name="Utility", voltage=grid_kv,
                         rating=f"Ssc {site.grid.sc_mva:g} MVA", col=centre, row=0))
    nodes.append(SldNode(id="poi", type="poi", name="POI (line)" if site.poi.has_line else "POI",
                         voltage=grid_kv, col=centre, row=1))
    nodes.append(SldNode(id="poi_meter", type="meter", name="POI meter", voltage=grid_kv, col=centre, row=2,
                         device=link("poi_meter", "meter", METER_ROLES)))
    nodes.append(SldNode(id="poi_breaker", type="breaker", name="POI breaker", col=centre, row=3))
    buses.append(SldBus(id="poi_bus", name="POI bus", voltage=grid_kv, row=4,
                        col_start=-0.5, col_end=columns - 0.5))
    connect("utility", "poi", "poi_meter", "poi_breaker", "poi_bus")
    plant_device = devices.get(("site", "site"))
    if plant_device is not None:
        nodes.append(SldNode(id="plant_controller", type="plant_controller", name="Plant controller",
                             col=centre + 1.5, row=2))

    def asset_column(kind: AssetKind, asset_id: str, name: str, column: float, top: str, top_row: float,
                     transformer: tuple[float, float, float] | None, rating: str) -> None:
        chain = [top]
        row = top_row + 1
        meter = meters_by_asset.get(asset_id)
        if meter is not None:
            nodes.append(SldNode(id=f"meter_{meter.id}", type="meter", name=meter.name, col=column, row=row,
                                 device=link("feeder_meter", meter.id, METER_ROLES)))
            chain.append(f"meter_{meter.id}")
        row += 1
        nodes.append(SldNode(id=f"brk_{asset_id}", type="breaker", name=f"{name} breaker", col=column, row=row))
        chain.append(f"brk_{asset_id}")
        row += 1
        if transformer is not None:
            nodes.append(SldNode(id=f"tx_{asset_id}", type="transformer", name=f"tx {asset_id}",
                                 rating=_transformer_rating(*transformer), col=column, row=row))
            chain.append(f"tx_{asset_id}")
        row += 1
        roles = ASSET_ROLES.get(kind)
        nodes.append(SldNode(
            id=asset_id, type=kind, name=name, rating=rating, col=column, row=row,
            device=link(kind, asset_id, roles) if roles else None,
        ))
        chain.append(asset_id)
        connect(*chain)

    column = 0
    for load in poi_loads:
        transformer = load.transformer
        asset_column("load", load.id, load.name, column, "poi_bus", 4,
                     (transformer.s_rated_kva, transformer.vn_hv_kv, transformer.vn_lv_kv) if transformer else None,
                     "load")
        column += 1

    for collector, assets in groups:
        span = max(len(assets), 1)
        middle = column + (span - 1) / 2
        tie = f"tie_{collector.id}"
        nodes.append(SldNode(id=tie, type="switch",
                             name=f"{collector.id} feeder" if collector.has_feeder else f"{collector.id} tie",
                             col=middle, row=5))
        bus = f"bus_{collector.id}"
        buses.append(SldBus(id=bus, name=f"{collector.id} bus", voltage=grid_kv, row=6,
                            col_start=column - 0.5, col_end=column + span - 0.5))
        connect("poi_bus", tie, bus)
        for index, (kind, item) in enumerate(assets):
            transformer = item.transformer
            if isinstance(item, PowerflowBess):
                rating = f"{item.p_discharge_max_kw / 1000:g} MW / {item.capacity_kwh / 1000:g} MWh"
            elif isinstance(item, PowerflowPv):
                rating = f"{item.p_max_kw / 1000:g} MWac / {item.dc_kwp / 1000:g} MWp"
            else:
                rating = "load"
            asset_column(kind, item.id, item.name, column + index, bus, 6,
                         (transformer.s_rated_kva, transformer.vn_hv_kv, transformer.vn_lv_kv)
                         if transformer else None, rating)
        column += span

    return SiteSld(schema_version=1, nodes=tuple(nodes), buses=tuple(buses), connections=tuple(connections))


def build_report_templates(site_key: str, site_name: str, point_id: PointIdResolver,
                           device_id: DeviceIdResolver) -> list[SeedReportTemplate]:
    """Prebuilt technical report templates, for the sites whose profile offers the functions they
    use (REPORT_TEMPLATE_SITES); none for the others."""
    if site_key not in REPORT_TEMPLATE_SITES:
        return []

    def device(name: str) -> str:
        return f"{site_key}-{name}"

    def template(name: str, description: str, definition: ReportDefinition) -> SeedReportTemplate:
        return SeedReportTemplate(
            site_name=site_name,
            template=ReportTemplateCreateRequest(name=name, description=description, definition=definition),
        )

    def points(*point_ids: int) -> list[ChartSeriesSource]:
        return [PointSeries(source="point", point_id=point) for point in point_ids]

    def function_series(*functions: str) -> list[ChartSeriesSource]:
        return [SiteFunctionSeries(source="site_function", function=function) for function in functions]

    def stat(label: str, point: int, which: PointStat) -> PointStatKpi:
        return PointStatKpi(source="point_stat", label=label, point_id=point, stat=which)

    def function_kpi(label: str, function: str, field: str) -> SiteFunctionKpi:
        return SiteFunctionKpi(source="site_function", label=label, function=function, field=field)

    controller, poi_meter, bess1, bess2, pv1 = (
        device("plant_controller"), device("poi_meter"), device("bess1"), device("bess2"), device("pv1"),
    )
    bess1_soc, bess2_soc = point_id(bess1, "SoC"), point_id(bess2, "SoC")
    bess1_power, bess2_power = point_id(bess1, "W"), point_id(bess2, "W")
    poi_power, poi_frequency, poi_power_factor = (
        point_id(poi_meter, "W"), point_id(poi_meter, "Hz"), point_id(poi_meter, "PF"),
    )
    poi_voltages = [point_id(poi_meter, name) for name in ("PhVphAB", "PhVphBC", "PhVphCA")]
    poi_currents = [point_id(poi_meter, name) for name in ("AphA", "AphB", "AphC")]
    pv_power, pv_available = point_id(pv1, "W"), point_id(pv1, "WAvail")
    site_pv_power, site_bess_power, site_bess_soc = (
        point_id(controller, "PvW"), point_id(controller, "BessW"), point_id(controller, "BessSoC"),
    )

    return [
        template(
            "Daily Site Operations Report",
            "Yesterday at the site: headline numbers, active and reactive power at the POI and the assets, "
            "PV output against available power, BESS power and state of charge, an hourly breakdown and the "
            "alarms raised.",
            ReportDefinition(
                window=CalendarWindow(kind="calendar", period="day", offset=-1),
                blocks=[
                    TextBlock(
                        id="summary", kind="text", title="Summary",
                        body=(
                            "Operations of {site_name} ({site_capacity}) from {window_start} to {window_end} "
                            f"({{timezone}}). PV peaked at {{point:{site_pv_power}.max}} kW against "
                            f"{{point:{pv_available}.max}} kW available. Fleet state of charge ranged from "
                            f"{{point:{site_bess_soc}.min}} to {{point:{site_bess_soc}.max}} %."
                        ),
                    ),
                    KpiBlock(
                        id="headline", kind="kpi", title="Headline",
                        items=[
                            function_kpi("POI peak (kW)", "site-poi-active-power", "peak"),
                            function_kpi("POI average (kW)", "site-poi-active-power", "average"),
                            function_kpi("Assets peak (kW)", "site-assets-active-power", "peak"),
                            function_kpi("POI reactive peak (kvar)", "site-poi-reactive-power", "peak"),
                            stat("PV peak (kW)", site_pv_power, "max"),
                            stat("BESS peak (kW)", site_bess_power, "max"),
                            stat("Fleet SoC min (%)", site_bess_soc, "min"),
                            stat("Fleet SoC max (%)", site_bess_soc, "max"),
                        ],
                    ),
                    ChartBlock(id="active_power", kind="chart", title="Active power: POI and assets",
                               series=function_series("site-poi-active-power", "site-assets-active-power")),
                    ChartBlock(id="reactive_power", kind="chart", title="Reactive power: POI and assets",
                               series=function_series("site-poi-reactive-power", "site-assets-reactive-power")),
                    ChartBlock(id="pv_output", kind="chart", title="PV output and available power",
                               series=points(pv_power, pv_available)),
                    ChartBlock(id="bess_power", kind="chart", title="BESS active power",
                               series=points(bess1_power, bess2_power)),
                    ChartBlock(id="bess_soc", kind="chart", title="BESS state of charge",
                               series=points(bess1_soc, bess2_soc), style="step"),
                    PointStatsTableBlock(
                        id="hourly", kind="point_stats_table", title="Hourly breakdown",
                        point_ids=[poi_power, site_pv_power, site_bess_power, site_bess_soc],
                        stats=["min", "max", "avg"], bucket="hour",
                    ),
                    AlarmEventsTableBlock(id="high_alarms", kind="alarm_events_table", title="High-severity alarms",
                                          severity="HIGH", limit=100),
                    AlarmEventsTableBlock(id="all_alarms", kind="alarm_events_table", title="All alarms", limit=200),
                ],
            ),
        ),
        template(
            "Weekly Technical Performance Report",
            "Last week's technical review: BESS fleet (power, state of charge, round trip efficiency), PV "
            "performance, POI power quality (voltage, current, frequency, power factor), daily tables and alarms.",
            ReportDefinition(
                window=CalendarWindow(kind="calendar", period="week", offset=-1),
                blocks=[
                    TextBlock(
                        id="overview", kind="text", title="Overview",
                        body=(
                            "Technical performance of {site_name} from {window_start} to {window_end} "
                            f"({{timezone}}). POI frequency stayed between {{point:{poi_frequency}.min}} and "
                            f"{{point:{poi_frequency}.max}} Hz; the lowest power factor was "
                            f"{{point:{poi_power_factor}.min}}."
                        ),
                    ),
                    KpiBlock(
                        id="bess_kpis", kind="kpi", title="BESS fleet",
                        items=[
                            stat("BESS 1 SoC min (%)", bess1_soc, "min"),
                            stat("BESS 1 SoC max (%)", bess1_soc, "max"),
                            stat("BESS 2 SoC min (%)", bess2_soc, "min"),
                            stat("BESS 2 SoC max (%)", bess2_soc, "max"),
                            stat("BESS 1 peak power (kW)", bess1_power, "max"),
                            stat("BESS 2 peak power (kW)", bess2_power, "max"),
                        ],
                    ),
                    ChartBlock(id="round_trip", kind="chart", title="Rolling round trip efficiency",
                               series=function_series("site-bess1-rolling-round-trip-efficiency",
                                                      "site-bess2-rolling-round-trip-efficiency")),
                    ChartBlock(id="bess_power", kind="chart", title="BESS active power",
                               series=points(bess1_power, bess2_power)),
                    ChartBlock(id="bess_soc", kind="chart", title="BESS state of charge",
                               series=points(bess1_soc, bess2_soc)),
                    PointStatsTableBlock(
                        id="bess_daily", kind="point_stats_table", title="BESS per day",
                        point_ids=[bess1_power, bess1_soc, bess2_power, bess2_soc],
                        stats=["min", "max", "avg"], bucket="day",
                    ),
                    KpiBlock(
                        id="pv_kpis", kind="kpi", title="PV performance",
                        items=[
                            stat("PV peak (kW)", pv_power, "max"),
                            stat("PV average (kW)", pv_power, "avg"),
                            stat("Available peak (kW)", pv_available, "max"),
                            stat("Available average (kW)", pv_available, "avg"),
                        ],
                    ),
                    ChartBlock(id="pv_output", kind="chart", title="PV output and available power",
                               series=points(pv_power, pv_available)),
                    PointStatsTableBlock(
                        id="pv_daily", kind="point_stats_table", title="PV per day",
                        point_ids=[pv_power, pv_available, point_id(pv1, "Var")],
                        stats=["min", "max", "avg"], bucket="day",
                    ),
                    KpiBlock(
                        id="power_quality_kpis", kind="kpi", title="POI power quality",
                        items=[
                            stat("Frequency min (Hz)", poi_frequency, "min"),
                            stat("Frequency max (Hz)", poi_frequency, "max"),
                            stat("Voltage AB min (kV)", poi_voltages[0], "min"),
                            stat("Voltage AB max (kV)", poi_voltages[0], "max"),
                            stat("Power factor min", poi_power_factor, "min"),
                            stat("Power factor average", poi_power_factor, "avg"),
                        ],
                    ),
                    ChartBlock(id="voltages", kind="chart", title="POI line-to-line voltages",
                               series=points(*poi_voltages)),
                    ChartBlock(id="currents", kind="chart", title="POI phase currents", series=points(*poi_currents)),
                    ChartBlock(id="frequency", kind="chart", title="POI frequency", series=points(poi_frequency)),
                    PointStatsTableBlock(
                        id="power_quality_daily", kind="point_stats_table", title="POI power quality per day",
                        point_ids=[*poi_voltages, poi_frequency, poi_power_factor],
                        stats=["min", "max", "avg"], bucket="day",
                    ),
                    AlarmEventsTableBlock(id="alarms", kind="alarm_events_table", title="Alarms", limit=500),
                ],
            ),
        ),
    ]


# One colour per asset across the dashboards, so a series reads the same everywhere.
POI_COLOR, PV_COLOR, BESS_COLOR, BESS2_COLOR, LOAD_COLOR, FORECAST_COLOR, LIMIT_COLOR = (
    "#2563eb", "#f59e0b", "#10b981", "#0ea5e9", "#8b5cf6", "#94a3b8", "#64748b",
)
RED, AMBER, GREEN = "#ef4444", "#f59e0b", "#22c55e"
# Fleet / BESS state of charge: low below 15 %, watch 15-25 % and above 90 %.
SOC_THRESHOLDS = [Threshold(value=0, color=RED), Threshold(value=15, color=AMBER),
                  Threshold(value=25, color=GREEN), Threshold(value=90, color=AMBER)]
# A 60 Hz grid: within +-0.05 Hz green, +-0.2 Hz amber, beyond red.
FREQUENCY_THRESHOLDS = [Threshold(value=0, color=RED), Threshold(value=59.8, color=AMBER),
                        Threshold(value=59.95, color=GREEN), Threshold(value=60.05, color=AMBER),
                        Threshold(value=60.2, color=RED)]


def status_codes(registers: PowerflowRegistersContract, kind: PowerflowDeviceKind, point: str) -> str:
    """An enum point's codes as the contract labels them: "0 off · 1 sleeping · ..." (the latest
    value tables show the number)."""
    (register,) = [register for register in registers.device_types[kind].registers if register.point == point]
    labels = register.enum_detail or {}
    return " · ".join(f"{code} {labels[code].lower().replace('_', ' ')}" for code in sorted(labels, key=int))


def build_dashboards(site_key: str, site: PowerflowSite, registers: PowerflowRegistersContract, site_name: str,
                     point_id: PointIdResolver, device_id: DeviceIdResolver) -> list[SeedDashboard]:
    """Prebuilt dashboards (on the Sites page, on the site's free ranks): a site overview for the operator, the
    BESS fleet, the POI's power quality, then daily patterns, equipment status and a readings log (together they
    use every panel type). For the sites in DASHBOARD_SITES; none for the others."""
    if site_key not in DASHBOARD_SITES:
        return []

    def device(name: str) -> str:
        return f"{site_key}-{name}"

    def point(device_suffix: str, point_name: str, label: str | None = None,
              color: str | None = None) -> PointTarget:
        return PointTarget(kind="point", point_id=point_id(device(device_suffix), point_name),
                           label=label, color=color)

    def function(name: str, label: str, color: str | None = None) -> SiteFunctionTarget:
        return SiteFunctionTarget(kind="site_function", function=name, label=label, color=color)

    def at(x: int, y: int, w: int, h: int) -> GridPosition:
        return GridPosition(x=x, y=y, w=w, h=h)

    def text(panel_id: str, title: str, grid: GridPosition, *lines: str) -> TextPanel:
        return TextPanel(id=panel_id, type="text", title=title, grid=grid, body="\n".join(lines))

    inverter_codes = status_codes(registers, "bess", "InvSt")
    soc_bands = "red below 15 %, amber 15-25 % and above 90 %, green in between"

    def dashboard(name: str, description: str, time: DashboardTime,
                  panels: list[DashboardPanel]) -> SeedDashboard:
        return SeedDashboard(
            site_name=site_name,
            dashboard=SiteDashboardCreateRequest(
                name=name, description=description,
                definition=DashboardDefinition(time=time, panels=panels),
            ),
        )

    overview = dashboard(
        "Site Overview",
        "The site at a glance: power at the POI, PV and BESS, fleet state of charge, PV and load "
        "against their forecasts, status and active alarms.",
        DashboardTime(range="1D", refresh_seconds=30),
        [
            StatPanel(id="poi_power", type="stat", title="POI active power", grid=at(0, 0, 6, 5),
                      targets=[point("poi_meter", "W", "POI", POI_COLOR)], decimals=0),
            StatPanel(id="pv_power", type="stat", title="PV output", grid=at(6, 0, 6, 5),
                      targets=[point("plant_controller", "PvW", "PV", PV_COLOR)], decimals=0),
            StatPanel(id="bess_power", type="stat", title="BESS power", grid=at(12, 0, 6, 5),
                      targets=[point("plant_controller", "BessW", "BESS", BESS_COLOR)], decimals=0),
            GaugePanel(id="fleet_soc", type="gauge", title="Fleet state of charge", grid=at(18, 0, 6, 5),
                       targets=[point("plant_controller", "BessSoC", "Fleet SoC")], min=0, max=100,
                       decimals=1, unit="%", thresholds=SOC_THRESHOLDS),
            TimeseriesPanel(
                id="power_flow", type="timeseries", title="Power flow", grid=at(0, 5, 15, 10),
                targets=[
                    point("poi_meter", "W", "POI", POI_COLOR),
                    point("plant_controller", "PvW", "PV", PV_COLOR),
                    point("plant_controller", "BessW", "BESS", BESS_COLOR),
                    point("load1", "W", "Load", LOAD_COLOR),
                ],
            ),
            LatestTablePanel(
                id="status", type="latest_table", title="Site status", grid=at(15, 5, 9, 10),
                show_device=False, show_time=False,
                targets=[
                    point("plant_controller", "GridMode", "Grid mode"),
                    point("plant_controller", "SiteHz", "Frequency"),
                    point("plant_controller", "SiteV", "Voltage"),
                    point("plant_controller", "SitePF", "Power factor"),
                    point("plant_controller", "NInvFlt", "Inverters in fault"),
                    point("bess1", "InvSt", "BESS 1 state"),
                    point("bess2", "InvSt", "BESS 2 state"),
                    point("pv1", "InvSt", "PV state"),
                    point("load1", "SupplySt", "Load supply"),
                ],
            ),
            TimeseriesPanel(
                id="pv_vs_forecast", type="timeseries", title="PV: actual, available and forecast",
                grid=at(0, 15, 12, 8),
                targets=[
                    point("pv1", "W", "Actual", PV_COLOR),
                    point("pv1", "WAvail", "Available", LIMIT_COLOR),
                    PvForecastTarget(kind="pv_forecast", variable="pv_ac_kw", label="Forecast", color=FORECAST_COLOR),
                ],
            ),
            TimeseriesPanel(
                id="load_vs_forecast", type="timeseries", title="Load: actual and forecast",
                grid=at(12, 15, 12, 8),
                targets=[
                    point("load1", "W", "Actual", LOAD_COLOR),
                    LoadForecastTarget(kind="load_forecast", variable="load_kw", label="Forecast",
                                       color=FORECAST_COLOR),
                ],
            ),
            AlarmsPanel(id="alarms", type="alarms", title="Alarms", grid=at(0, 23, 15, 11)),
            text(
                "guide", "Reading this dashboard", at(15, 23, 9, 11),
                "**Tiles** show the latest reading; the faint line behind it is the time range.",
                "",
                f"**Fleet state of charge**: {soc_bands}.",
                "",
                "**Grey lines** are forecasts: PV from the weather, load from similar past days.",
                "",
                "**Status codes**",
                f"- Grid mode: {status_codes(registers, 'site', 'GridMode')}",
                f"- Inverter state: {inverter_codes}",
                f"- Load supply: {status_codes(registers, 'load', 'SupplySt')}",
                "",
                "More detail on the *BESS Fleet* and *POI & Power Quality* dashboards.",
            ),
        ],
    )

    bess_fleet = dashboard(
        "BESS Fleet",
        "Both batteries side by side: state of charge, power, headroom to charge and discharge, "
        "inverter state and their alarms.",
        DashboardTime(range="1D", refresh_seconds=60),
        [
            GaugePanel(id="bess1_soc", type="gauge", title="BESS 1 state of charge", grid=at(0, 0, 6, 6),
                       targets=[point("bess1", "SoC", "BESS 1")], min=0, max=100, decimals=1, unit="%",
                       thresholds=SOC_THRESHOLDS),
            GaugePanel(id="bess2_soc", type="gauge", title="BESS 2 state of charge", grid=at(6, 0, 6, 6),
                       targets=[point("bess2", "SoC", "BESS 2")], min=0, max=100, decimals=1, unit="%",
                       thresholds=SOC_THRESHOLDS),
            StatPanel(
                id="headroom", type="stat", title="Fleet headroom", grid=at(12, 0, 12, 6), decimals=0,
                targets=[
                    point("plant_controller", "BessWAvailDisCha", "Can discharge", BESS_COLOR),
                    point("plant_controller", "BessWAvailCha", "Can charge", BESS2_COLOR),
                ],
            ),
            TimeseriesPanel(
                id="bess_power", type="timeseries", title="Active power", grid=at(0, 6, 12, 8),
                targets=[point("bess1", "W", "BESS 1", BESS_COLOR), point("bess2", "W", "BESS 2", BESS2_COLOR)],
            ),
            TimeseriesPanel(
                id="bess_soc", type="timeseries", title="State of charge", grid=at(12, 6, 12, 8),
                style="step", y_min=0, y_max=100,
                targets=[point("bess1", "SoC", "BESS 1", BESS_COLOR), point("bess2", "SoC", "BESS 2", BESS2_COLOR)],
            ),
            text(
                "guide", "Reading the fleet", at(0, 14, 12, 10),
                f"- **State of charge**: {soc_bands}.",
                "- **Headroom**: how much more power the fleet can discharge or charge right now, as the "
                "plant controller reports it.",
                "- **Active power** and **state of charge** are per battery; each has its own colour on "
                "every chart.",
                "",
                "**Status codes**",
                f"- Inverter state: {inverter_codes}",
                f"- Charge state: {status_codes(registers, 'bess', 'ChaSt')}",
            ),
            LatestTablePanel(
                id="bess_status", type="latest_table", title="Inverters", grid=at(12, 14, 12, 10),
                show_device=False, show_time=False,
                targets=[
                    point(bess, name, f"{asset} {quantity}")
                    for bess, asset in (("bess1", "BESS 1"), ("bess2", "BESS 2"))
                    for name, quantity in (("InvSt", "inverter state"), ("ChaSt", "charge state"),
                                           ("Var", "reactive power"), ("PF", "power factor"))
                ],
            ),
            AlarmsPanel(
                id="bess_alarms", type="alarms", title="BESS alarms", grid=at(0, 24, 24, 6),
                device_ids=[device_id(device(name)) for name in ("bess1", "bess2", "m_bess1", "m_bess2")],
            ),
        ],
    )

    power_quality = dashboard(
        "POI & Power Quality",
        "The grid connection: frequency, power factor, reactive power and losses, the POI's power "
        "against the assets', its voltages and currents, and each feeder's power.",
        DashboardTime(range="1D", refresh_seconds=60),
        [
            StatPanel(id="frequency", type="stat", title="Frequency", grid=at(0, 0, 6, 5), decimals=3,
                      targets=[point("poi_meter", "Hz", "POI")], thresholds=FREQUENCY_THRESHOLDS),
            StatPanel(id="power_factor", type="stat", title="Power factor", grid=at(6, 0, 6, 5), decimals=3,
                      targets=[point("poi_meter", "PF", "POI")]),
            StatPanel(id="reactive_power", type="stat", title="Reactive power", grid=at(12, 0, 6, 5), decimals=0,
                      targets=[point("poi_meter", "VAR", "POI", POI_COLOR)]),
            StatPanel(id="losses", type="stat", title="Site losses", grid=at(18, 0, 6, 5), decimals=1,
                      targets=[point("plant_controller", "WLoss", "Losses", LIMIT_COLOR)]),
            TimeseriesPanel(
                id="poi_vs_assets", type="timeseries", title="Active power: POI and assets", grid=at(0, 5, 12, 8),
                targets=[
                    function("site-poi-active-power", "POI", POI_COLOR),
                    function("site-assets-active-power", "Assets", BESS_COLOR),
                ],
            ),
            TimeseriesPanel(
                id="reactive", type="timeseries", title="Reactive power: POI and assets", grid=at(12, 5, 12, 8),
                targets=[
                    function("site-poi-reactive-power", "POI", POI_COLOR),
                    function("site-assets-reactive-power", "Assets", BESS_COLOR),
                ],
            ),
            TimeseriesPanel(
                id="voltages", type="timeseries", title="POI line-to-line voltages", grid=at(0, 13, 12, 8),
                y_min=round(site.grid.vn_kv * 0.9, 2), y_max=round(site.grid.vn_kv * 1.1, 2),  # nominal +-10 %
                targets=[point("poi_meter", name, label) for name, label in
                         (("PhVphAB", "AB"), ("PhVphBC", "BC"), ("PhVphCA", "CA"))],
            ),
            TimeseriesPanel(
                id="currents", type="timeseries", title="POI phase currents", grid=at(12, 13, 12, 8),
                targets=[point("poi_meter", name, label) for name, label in
                         (("AphA", "A"), ("AphB", "B"), ("AphC", "C"), ("AN", "Neutral"))],
            ),
            TimeseriesPanel(
                id="poi_frequency", type="timeseries", title="POI frequency", grid=at(0, 21, 12, 10),
                y_min=59.5, y_max=60.5,
                targets=[point("poi_meter", "Hz", "Frequency", POI_COLOR)],
            ),
            LatestTablePanel(
                id="feeders", type="latest_table", title="Feeders", grid=at(12, 21, 12, 10),
                show_device=False, show_time=False,
                targets=[
                    point(meter, name, f"{feeder} {quantity}")
                    for meter, feeder in (("m_bess1", "BESS 1"), ("m_bess2", "BESS 2"), ("m_pv1", "PV"))
                    for name, quantity in (("W", "active power"), ("VAR", "reactive power"), ("PF", "power factor"))
                ],
            ),
            text(
                "limits", "Limits used here", at(0, 31, 24, 5),
                "- **Frequency** (60 Hz): green within ±0.05 Hz, amber to ±0.2 Hz, red beyond; the chart "
                "shows 59.5-60.5 Hz.",
                f"- **Voltage**: nominal {site.grid.vn_kv:g} kV line to line; the chart shows ±10 %.",
                "- **Assets** is the sum of BESS 1, BESS 2 and PV, measured at their inverters.",
                "- **Feeders**: one meter per asset, between the asset and its collector bus.",
            ),
        ],
    )
    bess_discharge_kw = max(bess.p_discharge_max_kw for bess in site.bess)
    bess_charge_kw = max(bess.p_charge_max_kw for bess in site.bess)
    pv_max_kw = max(pv.p_max_kw for pv in site.pv)

    patterns = dashboard(
        "Daily Patterns",
        "A week by hour of day and how readings spread: when the site imports and exports, when PV "
        "produces and the load peaks, how tightly frequency holds and where the batteries sit.",
        DashboardTime(range="1W", refresh_seconds=300),
        [
            HeatmapPanel(id="poi_heatmap", type="heatmap", title="POI active power by hour", grid=at(0, 0, 12, 9),
                         targets=[point("poi_meter", "W", "POI", POI_COLOR)], decimals=0),
            HeatmapPanel(id="pv_heatmap", type="heatmap", title="PV output by hour", grid=at(12, 0, 12, 9),
                         targets=[point("pv1", "W", "PV", PV_COLOR)], decimals=0, color_min=0, color_max=pv_max_kw),
            HeatmapPanel(id="load_heatmap", type="heatmap", title="Load by hour", grid=at(0, 9, 12, 9),
                         targets=[point("load1", "W", "Load", LOAD_COLOR)], decimals=0),
            HistogramPanel(id="frequency_spread", type="histogram", title="POI frequency spread", grid=at(12, 9, 12, 9),
                           targets=[point("poi_meter", "Hz", "Frequency", POI_COLOR)], bins=40,
                           min=59.9, max=60.1, decimals=3),
            HistogramPanel(
                id="soc_spread", type="histogram", title="State of charge spread", grid=at(0, 18, 12, 9),
                bins=20, min=0, max=100, decimals=0, unit="%",
                targets=[point("bess1", "SoC", "BESS 1", BESS_COLOR), point("bess2", "SoC", "BESS 2", BESS2_COLOR)],
            ),
            HistogramPanel(
                id="power_factor_spread", type="histogram", title="Power factor spread", grid=at(12, 18, 12, 9),
                bins=25, decimals=2,
                targets=[point("poi_meter", "PF", "POI", POI_COLOR), point("pv1", "PF", "PV", PV_COLOR)],
            ),
            text(
                "guide", "Reading these patterns", at(0, 27, 24, 5),
                "- **Heatmaps**: one row per day, one column per hour of the day (site time); darker is a "
                "higher hourly average. PV is shaded from 0 to its rating "
                f"({pv_max_kw:g} kW), the others from their lowest to highest hour.",
                "- **Histograms** count every reading of the week in equal buckets; frequency is shown "
                "within ±0.1 Hz of 60 Hz, state of charge from 0 to 100 %. Readings outside are counted "
                "below or above.",
            ),
        ],
    )

    equipment = dashboard(
        "Equipment Status",
        "What each piece of equipment is doing and has done today: inverter, charge and grid states "
        "over time, the plant controller's alarm bits, each asset's power and charge against its "
        "rating, and whether every device is still being read.",
        DashboardTime(range="1D", refresh_seconds=30),
        [
            StateTimelinePanel(
                id="states", type="state_timeline", title="Operating states", grid=at(0, 0, 16, 10),
                targets=[
                    point("plant_controller", "GridMode", "Grid mode"),
                    point("bess1", "InvSt", "BESS 1 inverter"),
                    point("bess1", "ChaSt", "BESS 1 charge"),
                    point("bess2", "InvSt", "BESS 2 inverter"),
                    point("bess2", "ChaSt", "BESS 2 charge"),
                    point("pv1", "InvSt", "PV inverter"),
                    point("pv1", "ConnSt", "PV connection"),
                    point("load1", "SupplySt", "Load supply"),
                ],
            ),
            DataFreshnessPanel(id="freshness", type="data_freshness", title="Device communication",
                               grid=at(16, 0, 8, 10), stale_after_seconds=60),
            StateTimelinePanel(
                id="controller_alarms", type="state_timeline", title="Plant controller alarms", grid=at(0, 10, 16, 7),
                targets=[
                    PointTarget(kind="point", point_id=point_id(device("plant_controller"), "Alrm"), bit=bit,
                                label=label)
                    for bit, label in ((0, "Device comm loss"), (2, "POI meter fail"), (4, "Export limit active"),
                                       (5, "Control disabled"))
                ],
            ),
            BarGaugePanel(
                id="soc_bars", type="bar_gauge", title="State of charge", grid=at(16, 10, 8, 7),
                orientation="vertical", min=0, max=100, decimals=0, unit="%", thresholds=SOC_THRESHOLDS,
                targets=[point("bess1", "SoC", "BESS 1"), point("bess2", "SoC", "BESS 2"),
                         point("plant_controller", "BessSoC", "Fleet")],
            ),
            BarGaugePanel(
                id="asset_power", type="bar_gauge", title="Asset power now", grid=at(0, 17, 16, 6),
                min=-bess_charge_kw, max=max(bess_discharge_kw, pv_max_kw), decimals=0,
                targets=[point("bess1", "W", "BESS 1", BESS_COLOR), point("bess2", "W", "BESS 2", BESS2_COLOR),
                         point("pv1", "W", "PV", PV_COLOR), point("load1", "W", "Load", LOAD_COLOR)],
            ),
            text(
                "guide", "Reading equipment status", at(16, 17, 8, 6),
                "- **Bands** show each state as it changed through the day; hover for the time.",
                "- **Alarm lanes** are single bits of the plant controller's alarm word.",
                f"- **Asset power**: -{bess_charge_kw:g} kW (charging) to {max(bess_discharge_kw, pv_max_kw):g} kW.",
                "- **Stale**: no reading in the last minute.",
            ),
        ],
    )

    readings_log = dashboard(
        "Readings Log",
        "The raw readings behind the charts, newest first, ready to download as CSV: the POI meter, "
        "BESS 1 and the PV inverter over the last six hours.",
        DashboardTime(range="6H", refresh_seconds=60),
        [
            TablePanel(
                id="poi_log", type="table", title="POI meter", grid=at(0, 0, 12, 12), max_rows=2000,
                targets=[point("poi_meter", name, label) for name, label in
                         (("W", "Active power"), ("VAR", "Reactive power"), ("PF", "Power factor"), ("Hz", "Frequency"))],
            ),
            TablePanel(
                id="bess_log", type="table", title="BESS 1", grid=at(12, 0, 12, 12), max_rows=2000,
                targets=[point("bess1", name, label) for name, label in
                         (("W", "Active power"), ("SoC", "State of charge"), ("ChaSt", "Charge state"))],
            ),
            TablePanel(
                id="pv_log", type="table", title="PV inverter", grid=at(0, 12, 16, 10), newest_first=False, max_rows=500,
                targets=[point("pv1", name, label) for name, label in
                         (("W", "Active power"), ("WAvail", "Available"), ("InvSt", "State"))],
            ),
            DataFreshnessPanel(
                id="meter_freshness", type="data_freshness", title="Meters", grid=at(16, 12, 8, 6),
                stale_after_seconds=30,
                device_ids=[device_id(device(name)) for name in ("poi_meter", "m_bess1", "m_bess2", "m_pv1")],
            ),
            text(
                "guide", "Using the log", at(16, 18, 8, 4),
                "Each table is one device, one row per reading time. **Download CSV** saves every row of the time range "
                "(up to the table's row limit). The PV table runs oldest first.",
            ),
        ],
    )
    return [overview, bess_fleet, power_quality, patterns, equipment, readings_log]


def build_seed(site_key: str, registers: PowerflowRegistersContract,
               sites: PowerflowSitesContract) -> SeedData:
    """The seed for one of powerflow's default sites (e.g. "2bess_1pv")."""
    if site_key not in sites.sites:
        raise ValueError(f"powerflow has no default site {site_key!r} (sites: {sorted(sites.sites)})")
    site = sites.sites[site_key]
    site_request = build_site(site_key, site)
    devices = [build_device(site_key, device, registers, site_request.name) for device in site.devices]
    pv_by_id = {pv.id: pv for pv in site.pv}
    points: dict[str, list[DevicePointCreateRequest]] = {}
    for device in site.devices:
        name = device_name(site_key, device)
        demo = [register for register in registers.device_types[device.kind].registers if register.demo]
        validate_device_registers(name, demo)
        points[name] = [build_point(register, device.base) for register in demo]
    return SeedData(
        sites=[site_request],
        devices=devices,
        device_points=points,
        point_links=lambda point_id: build_point_links(site_key, site, point_id),
        site_slds=lambda point_id, device_id: {
            site_request.name: build_sld(site_key, site, point_id, device_id)
        },
        pv_arrays={
            device_name(site_key, device): build_pv_array(pv_by_id[device.asset_id])
            for device in site.devices
            if device.kind == "pv"
        },
        report_templates=lambda point_id, device_id: build_report_templates(
            site_key, site_request.name, point_id, device_id
        ),
        dashboards=lambda point_id, device_id: build_dashboards(
            site_key, site, registers, site_request.name, point_id, device_id
        ),
    )


def powerflow_seed_data(site_key: str) -> SeedData:
    return build_seed(
        site_key,
        load_registers(default_contract_path(REGISTERS_CONTRACT)),
        load_sites(default_contract_path(SITES_CONTRACT)),
    )
