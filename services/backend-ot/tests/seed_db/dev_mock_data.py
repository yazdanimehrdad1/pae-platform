"""
Mock data for local development and DB seeding.

Organized as:
  SITES         — site records (hand-written)
  DEVICES       — devices, keyed to their site by site_name
  DEVICE_POINTS — NATIVE device points per device, keyed by device name
  virtual_points — VIRTUAL example points (hand-written), built once the input point IDs exist
  user_alarms    — USER example alarms (hand-written), built once the point and device IDs exist
  site_slds     — single line diagram per site (hand-written), built once the device and point IDs exist

DEVICES and DEVICE_POINTS are NOT hand-written: they are built from mock-modbus's published
register map, `contracts/modbus/mock-modbus.devices.json` (see `mock_modbus_seed.py`), so the
dev historian polls exactly the devices and registers the simulator serves. To change what
gets seeded, change the mock device files and run `make -C services/mock-modbus contract`.

Each point carries its own ``poll_kind``; the device's ``scan_ranges`` are
computed from these points by the seed script (see
``helpers.device_points.scan_range_computation.compute_device_scan_ranges``)
rather than being stored by hand.

Every record is the app's own request model, so invalid seed data (e.g. a data_type
that no longer exists) fails at import instead of at insert time.
"""

from collections.abc import Callable

from mock_modbus_seed import build_seed, default_contract_path, load_contract

from schemas.api_models import (
    Coordinates,
    DevicePointCreateRequest,
    Location,
    SiteCreateRequest,
    SiteSld,
    SldBus,
    SldConnection,
    SldDeviceLink,
    SldNode,
    VirtualCalculationDefinition,
    VirtualCase,
    VirtualCondition,
    VirtualConditionDefinition,
    VirtualConditionGroup,
    VirtualPointCreateRequest,
)
from schemas.api_models.alarms import AlarmDefinitionCreateRequest, CommsStaleAlarm, ThresholdAlarm
from schemas.tests_models import SeedAlarm, SeedData, SeedDevice, SeedVirtualPoint

# ---------------------------------------------------------------------------
# Sites
# ---------------------------------------------------------------------------

SITES: list[SiteCreateRequest] = [
    SiteCreateRequest(
        client_id="alpha-corp",
        name="Alpha Solar Farm",
        location=Location(street="100 Solar Way", city="San Diego", state="CA", zip_code=92101),
        operator="PAE",
        capacity="5MW",
        description="Alpha dev site — the mock-modbus devices (PV inverter, BESS, PV plant)",
        coordinates=Coordinates(lat=32.7157, lng=-117.1611),
        profile="alpha_solar",
        timezone="America/Los_Angeles",
    ),
]

# ---------------------------------------------------------------------------
# Single line diagrams — the seeder writes them to site_slds (the only place an SLD lives).
# A DRAFT topology built from the mock devices, not a real site's one-line.
# ---------------------------------------------------------------------------

_PLANT_INVERTERS = ("inv01", "inv02", "inv03", "inv04")


def site_slds(point_id: Callable[[str, str], int], device_id: Callable[[str], int]) -> dict[str, SiteSld]:
    """Single line diagram per site name. `point_id(device_name, point_name)` / `device_id(device_name)`
    resolve the device links. The POI meter has no line-to-line voltage or neutral current points in
    the mock, so vab/vbc/vca/in stay unmapped (shown as not available)."""
    pv, bess, plant = "mock-device-1", "mock-device-2", "mock-device-3"
    return {
        SITES[0].name: SiteSld(
            schema_version=1,
            nodes=(
                SldNode(id="utility", type="grid", name="Utility Grid", voltage="34.5 kV", col=2, row=0),
                SldNode(
                    id="poi_meter", type="meter", name="POI Meter", voltage="34.5 kV", col=2, row=1,
                    device=SldDeviceLink(
                        device_id=device_id(plant),
                        points={
                            "ia": point_id(plant, "poi_current_a"),
                            "ib": point_id(plant, "poi_current_b"),
                            "ic": point_id(plant, "poi_current_c"),
                        },
                    ),
                ),
                SldNode(id="main_breaker", type="breaker", name="Main Breaker", col=2, row=2),
                SldNode(
                    id="pv_inverter", type="pv", name="PV Inverter (device_1)", rating="3 kW", col=0, row=4,
                    device=SldDeviceLink(
                        device_id=device_id(pv),
                        points={"power": point_id(pv, "active_power"), "irradiance": point_id(pv, "solar_irradiance")},
                    ),
                ),
                SldNode(
                    id="bess", type="bess", name="BESS (device_2)", rating="10 kW", col=1, row=4,
                    device=SldDeviceLink(
                        device_id=device_id(bess),
                        points={
                            "soc": point_id(bess, "state_of_charge"),
                            "power": point_id(bess, "inverter_output_power"),
                            "mode": point_id(bess, "battery_state"),
                        },
                    ),
                ),
                SldNode(
                    id="plant_controller", type="plant_controller", name="PV Plant (device_3)", rating="3.3 MW",
                    col=3, row=4,
                ),
                *(
                    SldNode(id=inverter, type="inverter", name=inverter.upper(), col=1.5 + index, row=6)
                    for index, inverter in enumerate(_PLANT_INVERTERS)
                ),
            ),
            buses=(
                SldBus(id="mv_bus", name="MV Bus", voltage="34.5 kV", row=3, col_start=-0.5, col_end=4.5),
                SldBus(id="plant_bus", name="Plant Collector Bus", row=5, col_start=1, col_end=5),
            ),
            connections=(
                SldConnection(from_id="utility", to_id="poi_meter"),
                SldConnection(from_id="poi_meter", to_id="main_breaker"),
                SldConnection(from_id="main_breaker", to_id="mv_bus"),
                SldConnection(from_id="mv_bus", to_id="pv_inverter"),
                SldConnection(from_id="mv_bus", to_id="bess"),
                SldConnection(from_id="mv_bus", to_id="plant_controller"),
                SldConnection(from_id="plant_controller", to_id="plant_bus"),
                *(SldConnection(from_id="plant_bus", to_id=inverter) for inverter in _PLANT_INVERTERS),
            ),
        ),
    }


# ---------------------------------------------------------------------------
# Devices + device points — one per mock-modbus device / register, from the contract
# ---------------------------------------------------------------------------

DEVICES: list[SeedDevice]
DEVICE_POINTS: dict[str, list[DevicePointCreateRequest]]
DEVICES, DEVICE_POINTS = build_seed(load_contract(default_contract_path()), site_name=SITES[0].name)

# ---------------------------------------------------------------------------
# Virtual points — hand-written examples of both kinds, reading across devices
# ---------------------------------------------------------------------------


def virtual_points(point_id: Callable[[str, str], int]) -> list[SeedVirtualPoint]:
    """`point_id(device_name, point_name)` resolves an input; the seeder calls this after NATIVE."""
    pv, bess = "mock-device-1", "mock-device-2"
    return [
        SeedVirtualPoint(
            device_name=pv,
            point=VirtualPointCreateRequest(
                name="SITE_AC_POWER",
                unit="W",
                point_class="ANALOG",
                definition=VirtualCalculationDefinition(
                    kind="calculation",
                    function="sum",
                    inputs=[point_id(pv, "active_power"), point_id(bess, "inverter_output_power")],
                ),
            ),
        ),
        SeedVirtualPoint(
            device_name=bess,
            point=VirtualPointCreateRequest(
                name="BESS_READY",
                point_class="BINARY",
                definition=VirtualConditionDefinition(
                    kind="condition",
                    cases=[
                        VirtualCase(
                            output=2,
                            label="fault",
                            when=VirtualConditionGroup(match="any", items=[
                                VirtualCondition(point_id=point_id(bess, "battery_state"), operator="==", value=5),
                                VirtualCondition(point_id=point_id(bess, "alarm_status_flags"), operator="bit_set", bit=7),
                            ]),
                        ),
                        VirtualCase(
                            output=1,
                            label="ready",
                            when=VirtualConditionGroup(match="all", items=[
                                VirtualCondition(point_id=point_id(bess, "state_of_charge"), operator=">=", value=20),
                                VirtualCondition(point_id=point_id(bess, "system_control_flags"), operator="bit_set", bit=1),
                            ]),
                        ),
                    ],
                    default_output=0,
                    default_label="not ready",
                ),
            ),
        ),
    ]


# ---------------------------------------------------------------------------
# Alarms: hand-written user alarms (profile alarms come from the site profile's code).
# PLACEHOLDERS: they only exercise each rule kind in the dev stack; they are not real alarms.
# ---------------------------------------------------------------------------


def user_alarms(point_id: Callable[[str, str], int], device_id: Callable[[str], int]) -> list[SeedAlarm]:
    """`point_id(device_name, point_name)` / `device_id(device_name)` resolve the references."""
    bess = "mock-device-2"
    return [
        SeedAlarm(
            site_name=SITES[0].name,
            alarm=AlarmDefinitionCreateRequest(
                name="placeholder_user_alarm_1",
                severity="MEDIUM",
                message="PLACEHOLDER user alarm 1 (threshold): state_of_charge < 20 %",
                rule=ThresholdAlarm(
                    kind="threshold",
                    condition=VirtualCondition(point_id=point_id(bess, "state_of_charge"), operator="<", value=20),
                    delay_sec=60,
                    deadband=2,
                ),
            ),
        ),
        SeedAlarm(
            site_name=SITES[0].name,
            alarm=AlarmDefinitionCreateRequest(
                name="placeholder_user_alarm_2",
                severity="HIGH",
                message="PLACEHOLDER user alarm 2 (comms stale): no successful poll for 60 s",
                rule=CommsStaleAlarm(kind="comms_stale", device_id=device_id(bess), stale_after_sec=60),
            ),
        ),
    ]


def mock_modbus_seed_data() -> SeedData:
    """The mock-modbus site as one seed bundle."""
    return SeedData(
        sites=SITES,
        devices=DEVICES,
        device_points=DEVICE_POINTS,
        virtual_points=virtual_points,
        user_alarms=user_alarms,
        site_slds=site_slds,
    )


# ---------------------------------------------------------------------------
# The edge-mode dev site: the same mock-modbus devices, read by the dev stack's edge-collector
# instead of the cloud poller. Its own seed (the seeder matches devices by name within one run).
# ---------------------------------------------------------------------------

EDGE_SITE = SiteCreateRequest(
    client_id="alpha-corp",
    name="Site With Edge Box",
    location=Location(street="100 Solar Way", city="San Diego", state="CA", zip_code=92101),
    operator="PAE",
    capacity="5MW",
    description=(
        "Edge dev site: the mock-modbus devices, read by the dev stack's edge-collector "
        "(make seed-edge-site pairs it); same registers as Alpha Solar Farm, which the cloud polls"
    ),
    coordinates=Coordinates(lat=32.7157, lng=-117.1611),
    timezone="America/Los_Angeles",
    acquisition_mode="edge",
)


def mock_modbus_edge_seed_data() -> SeedData:
    """The edge-mode site on the mock-modbus devices (no profile, SLD or alarms: Alpha has those)."""
    devices, points = build_seed(load_contract(default_contract_path()), site_name=EDGE_SITE.name)
    return SeedData(sites=[EDGE_SITE], devices=devices, device_points=points)
