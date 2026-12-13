"""The RICU site: a 480 V switchboard with five SEL-751 feeder relays, two CE+T multiport
converters (each with an EOS zinc battery and a PV array), an EOS battery per converter, an
Invinity flow battery (behind a Delta PCS) and an Amber Kinetics flywheel.

Every device except the flywheel is read from the site's SEL RTAC (the data aggregator, at
AGGREGATOR_HOST), so those devices read from the aggregator and the site has a cloud link (vpn) to
it. The flywheel is read directly at FLYWHEEL_HOST.

The point lists are a shortlist of the RTAC's Modbus server map (RTAC_SERVER_MODBUS.HREG_xxxxx)
and the flywheel's own map: what operators and the EMS need, not every register. Scales are
1 / the RTAC's REAL_TO_DINT multiplier.

Open items (fix here, or through the UI once seeded):
- MODBUS_ADDRESS_MODE: whether the HREG numbers are zero- or one-based is not confirmed yet.
- Unit ids (server_address) are assumed 1 for the RTAC and the flywheel.
- The site's location, capacity and timezone are placeholders.
- Flywheel: scales are 1 until its SunSpec scale-factor registers are read once; the 32-bit
  widths of P/Q/setpoints and the energy counters come from address gaps, not the vendor map;
  OperationState / CommsHealth / ControlMethod and the event words have no labels yet.
- Relay M's P and Q are INT16 x0.1 W, so they wrap above +-327 kW.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from schemas.api_models import (
    CloudLinkUpsertRequest,
    DeviceCreateRequest,
    DevicePointCreateRequest,
    Location,
    SiteCreateRequest,
    StandardizedPointLinkRequest,
)
from schemas.api_models.types import DataType, DeviceType, PointClass, Severity, register_size
from schemas.tests_models import PointIdResolver, SeedData, SeedDevice, SeedPointLink

SITE_NAME = "RICU"
AGGREGATOR_HOST = "192.168.168.201"
FLYWHEEL_HOST = "192.168.168.226"
MODBUS_PORT = 502
RTAC_UNIT_ID = 1
FLYWHEEL_UNIT_ID = 1
MODBUS_ADDRESS_MODE = "zero_based"

SITE = SiteCreateRequest(
    client_id="ricu",
    name=SITE_NAME,
    location=Location(street="TBD", city="TBD", state="TBD", zip_code=0),
    operator="PAE",
    capacity="TBD",
    description=(
        "New 400 A 480Y/277V 3PH 4W switchboard 'RICU'. Devices read from the SEL RTAC aggregator "
        f"({AGGREGATOR_HOST}); the flywheel is read directly ({FLYWHEEL_HOST})."
    ),
    acquisition_mode="cloud",
)

CLOUD_LINK = CloudLinkUpsertRequest(
    aggregator_host=AGGREGATOR_HOST, aggregator_port=MODBUS_PORT, link_type="vpn"
)


# ---------------------------------------------------------------------------
# Point builders
# ---------------------------------------------------------------------------


def _point(
    name: str,
    address: int,
    data_type: DataType,
    point_class: PointClass,
    unit: str | None = None,
    scale: float = 1.0,
    severity: Severity | None = None,
    enum_labels: dict[str, str] | None = None,
    bit_labels: dict[str, str] | None = None,
) -> DevicePointCreateRequest:
    return DevicePointCreateRequest(
        name=name,
        poll_kind="holding",
        address=address,
        size=register_size(data_type),
        data_type=data_type,
        scale_factor=scale,
        unit=unit,
        point_class=point_class,
        severity=severity,
        enum_detail=enum_labels,
        bitfield_detail=bit_labels,
    )


def _analog(
    name: str, address: int, unit: str | None, scale: float, data_type: DataType = "int16"
) -> DevicePointCreateRequest:
    return _point(name, address, data_type, "ANALOG", unit=unit, scale=scale)


def _flag(
    name: str, address: int, point_class: PointClass = "BINARY", severity: Severity | None = None
) -> DevicePointCreateRequest:
    """One RTAC binary register (0 or 1)."""
    return _point(name, address, "bool", point_class, severity=severity)


# ---------------------------------------------------------------------------
# SEL-751 feeder relays: 11 points each, base + 20 per relay
# ---------------------------------------------------------------------------

# (name, offset from the relay's base, unit, scale)
_RELAY_POINTS: list[tuple[str, int, str, float]] = [
    ("FREQ", 0, "Hz", 0.1),
    ("IA", 2, "A", 0.1),
    ("IB", 3, "A", 0.1),
    ("IC", 4, "A", 0.1),
    ("IN", 6, "A", 0.1),
    ("P", 7, "W", 10),
    ("Q", 9, "VAR", 10),
    ("VAB", 11, "V", 0.1),
    ("VBC", 12, "V", 0.1),
    ("VCA", 13, "V", 0.1),
    ("VDC", 14, "V", 0.1),
]


def relay_points(base: int) -> list[DevicePointCreateRequest]:
    return [
        _analog(name, base + offset, unit, scale) for name, offset, unit, scale in _RELAY_POINTS
    ]


# ---------------------------------------------------------------------------
# CE+T multiport converters: one device per port. Analog block at 10000 (CE+T 3) / 10058
# (CE+T 4); binary block (one 0/1 register per bit) at 12000 / 12192.
# ---------------------------------------------------------------------------

# (name, offset from the analog base, unit, scale)
_CET_AC_ANALOG: list[tuple[str, int, str | None, float]] = [
    ("EXPORT_POWER_LIMIT", 0, "kW", 0.1),
    ("FREQ", 1, "Hz", 0.1),
    ("FREQ_SETPOINT", 2, "Hz", 0.1),
    ("IA", 3, "A", 0.1),
    ("IB", 4, "A", 0.1),
    ("IC", 5, "A", 0.1),
    ("IMPORT_POWER_LIMIT", 6, "kW", 0.1),
    ("P", 7, "W", 10),
    ("PF", 8, None, 0.1),
    ("Q", 9, "VAR", 10),
    ("P_SETPOINT", 10, "kW", 0.1),
    ("SOFT_CURRENT_LIMIT", 11, "A", 0.1),
    ("SOFT_CURRENT_LIMIT_1", 12, "A", 0.1),
    ("VAB", 13, "V", 0.1),
    ("VBC", 14, "V", 0.1),
    ("VCA", 15, "V", 0.1),
    ("VOLTAGE_SETPOINT", 16, "V", 0.1),
]

_CET_BATTERY_ANALOG: list[tuple[str, int, str | None, float]] = [
    ("CURRENT_SETPOINT", 17, "A", 0.1),
    ("EXPORT_POWER_LIMIT", 18, "kW", 0.1),
    ("I", 19, "A", 0.1),
    ("IMPORT_POWER_LIMIT", 20, "kW", 0.1),
    ("MAX_VOLTAGE_LIMIT", 21, "V", 0.1),
    ("MIN_VOLTAGE_LIMIT", 22, "V", 0.1),
    ("P", 23, "W", 10),
    ("REAL_POWER_KW", 24, "kW", 0.1),
    ("SOFT_CURRENT_LIMIT", 25, "A", 0.1),
    ("SOFT_CURRENT_LIMIT_1", 26, "A", 0.1),
    ("V", 27, "V", 0.1),
    ("VOLTAGE_SETPOINT", 28, "V", 0.1),
    ("VOLTAGE_V", 29, "V", 0.1),
]

_CET_PV_ANALOG: list[tuple[str, int, str | None, float]] = [
    ("CURRENT_SETPOINT", 30, "A", 0.1),
    ("EXPORT_POWER_LIMIT", 31, "kW", 0.1),
    ("I", 32, "A", 0.1),
    ("IMPORT_POWER_LIMIT", 33, "kW", 0.1),
    ("MAX_VOLTAGE_LIMIT", 34, "V", 0.1),
    ("MIN_VOLTAGE_LIMIT", 35, "V", 0.1),
    ("MPPT_MIN_V_START", 36, "V", 0.1),
    ("MPPT_MIN_V_STOP", 37, "V", 0.1),
    ("MPPT_START_TIME", 38, "min", 0.1),
    ("MPPT_STOP_TIME", 39, "min", 0.1),
    ("P", 40, "W", 10),
    ("P_SETPOINT", 41, "kW", 0.1),
    ("SOFT_CURRENT_LIMIT", 42, "A", 0.1),
    ("SOFT_CURRENT_LIMIT_1", 43, "A", 0.1),
    ("V", 44, "V", 0.1),
    ("VOLTAGE_SETPOINT", 45, "V", 0.1),
]

# The ACTIVE alarm bits kept (the unit has tripped or is unsafe): (name, offset, severity).
# HAS_ALARM / HAS_CRITICAL_ALARM cover the rest.
_CET_ALARMS: list[tuple[str, int, Severity]] = [
    ("ALARM_GFDI", 0, "HIGH"),
    ("ALARM_IMI", 2, "HIGH"),
    ("ALARM_LINK_OI", 4, "HIGH"),
    ("ALARM_HEATSINK_TEMP", 24, "MEDIUM"),
    ("ALARM_AC1_ISLAND_DETECTED", 36, "MEDIUM"),
    ("ALARM_WATCHDOG", 74, "HIGH"),
    ("ALARM_E_STOP", 76, "HIGH"),
    ("ALARM_ARC_FAULT", 80, "HIGH"),
    ("ALARM_COMMS_PROC_SHUTDOWN", 82, "HIGH"),
    ("ALARM_AC1_SURGE_DETECTED", 84, "HIGH"),
    ("ALARM_LINK_AC_SWITCH_BREAKDOWN", 86, "HIGH"),
    ("ALARM_LINK_DC_SWITCH_BREAKDOWN", 88, "HIGH"),
    ("ALARM_EXT_FAN_LOCKED", 90, "MEDIUM"),
    ("ALARM_CONDUCTION_FAULT", 104, "HIGH"),
    ("ALARM_DC_OV", 112, "HIGH"),
    ("ALARM_LINK_OV", 124, "HIGH"),
]

_CET_STATUS: list[tuple[str, int]] = [
    ("HAS_ALARM", 128),
    ("HAS_CRITICAL_ALARM", 160),
    ("IMPORTING", 161),
    ("OFFLINE", 162),
    ("OPERMODE_AUTO", 163),
]

# One-hot port modes (the LIMIT_TO_* modes are left out).
_CET_AC_MODES: list[tuple[str, int]] = [
    ("MODE_FACILITY_POWER", 165),
    ("MODE_GRID_POWER", 166),
    ("MODE_IDLE", 167),
    ("MODE_NET", 170),
]
_CET_BATTERY_MODES: list[tuple[str, int]] = [
    ("MODE_CURRENT", 171),
    ("MODE_DC_BUS", 172),
    ("MODE_IDLE", 173),
    ("MODE_NET", 177),
    ("MODE_POWER", 178),
    ("MODE_VOLT", 179),
]
_CET_PV_MODES: list[tuple[str, int]] = [
    ("MODE_CURRENT", 180),
    ("MODE_DC_BUS", 181),
    ("MODE_IDLE", 182),
    ("MODE_MPPT", 185),
    ("MODE_NET", 186),
    ("MODE_POWER", 187),
    ("MODE_VOLT", 188),
]


@dataclass(frozen=True)
class CetBlocks:
    analog_base: int
    binary_base: int


CET_3 = CetBlocks(analog_base=10000, binary_base=12000)
CET_4 = CetBlocks(analog_base=10058, binary_base=12192)


def _cet_analog(
    blocks: CetBlocks, rows: list[tuple[str, int, str | None, float]]
) -> list[DevicePointCreateRequest]:
    return [
        _analog(name, blocks.analog_base + offset, unit, scale)
        for name, offset, unit, scale in rows
    ]


def _cet_modes(blocks: CetBlocks, rows: list[tuple[str, int]]) -> list[DevicePointCreateRequest]:
    return [_flag(name, blocks.binary_base + offset) for name, offset in rows]


def cet_ac_points(blocks: CetBlocks) -> list[DevicePointCreateRequest]:
    """Port 1 (AC grid): the grid-side analogs and everything about the whole unit."""
    return [
        *_cet_analog(blocks, _CET_AC_ANALOG),
        *[
            _flag(name, blocks.binary_base + offset, "ALARM", severity)
            for name, offset, severity in _CET_ALARMS
        ],
        *_cet_modes(blocks, _CET_STATUS),
        *_cet_modes(blocks, _CET_AC_MODES),
    ]


def cet_battery_points(blocks: CetBlocks) -> list[DevicePointCreateRequest]:
    """Port 2 (DC2, the EOS battery), as the converter sees it."""
    return [*_cet_analog(blocks, _CET_BATTERY_ANALOG), *_cet_modes(blocks, _CET_BATTERY_MODES)]


def cet_pv_points(blocks: CetBlocks) -> list[DevicePointCreateRequest]:
    """Port 3 (DC3, the PV array)."""
    return [*_cet_analog(blocks, _CET_PV_ANALOG), *_cet_modes(blocks, _CET_PV_MODES)]


# ---------------------------------------------------------------------------
# EOS zinc batteries: block at 10116 (EOS 1) / 10317 (EOS 2); per-string data left out
# ---------------------------------------------------------------------------

# (name, address in the EOS 1 block, class, unit); every point is int16, scale 0.1
_EOS_POINTS: list[tuple[str, int, PointClass, str | None]] = [
    ("CHARGE_POWER_LIMIT", 10132, "ANALOG", "kW"),
    ("DISCHARGE_POWER_LIMIT", 10135, "ANALOG", "kW"),
    ("BLOCK_CURRENT", 10137, "ANALOG", "A"),
    ("COMBINER_HUMIDITY", 10138, "ANALOG", "%"),
    ("COMBINER_TEMP", 10139, "ANALOG", "°C"),
    ("BLOCK_POWER", 10140, "ANALOG", "kW"),
    ("BLOCK_VOLTAGE", 10141, "ANALOG", "V"),
    ("AVG_CELL_VOLTAGE", 10142, "ANALOG", "V"),
    ("POWER_REQUEST", 10143, "ANALOG", "kW"),
    ("BATTERY_VOLTAGE", 10144, "ANALOG", "V"),
    ("MAX_CHARGE_CURRENT", 10145, "ANALOG", "A"),
    ("MAX_DISCHARGE_CURRENT", 10146, "ANALOG", "A"),
    ("TOTAL_DC_CURRENT", 10147, "ANALOG", "A"),
    ("OPER_CHARGE_STATUS", 10155, "BINARY", None),
    ("OPER_DISCHARGE_STATUS", 10156, "BINARY", None),
    ("SOC", 10158, "ANALOG", "%"),
    ("STATE_OF_CHARGE", 10159, "ANALOG", "%"),
    ("SOH", 10160, "ANALOG", "%"),
    ("BLOCK_STATUS", 10167, "BINARY", None),
    ("STRING_A_TEMP_MAX", 10305, "ANALOG", "°C"),
    ("STRING_B_TEMP_MAX", 10306, "ANALOG", "°C"),
    ("STRINGS_CONNECTED", 10307, "ANALOG", None),
    ("CONTROL_MODE", 10308, "BINARY", None),
    ("MIN_MODULE_VOLTAGE", 10309, "ANALOG", "V"),
]

EOS_2_OFFSET = 201


def eos_points(offset: int) -> list[DevicePointCreateRequest]:
    return [
        _point(name, address + offset, "int16", point_class, unit=unit, scale=0.1)
        for name, address, point_class, unit in _EOS_POINTS
    ]


# ---------------------------------------------------------------------------
# Invinity flow battery (behind the Delta PCS): every point is int16, scale 0.1
# ---------------------------------------------------------------------------

_INVINITY_POINTS: list[tuple[str, int, PointClass, str | None]] = [
    ("SOC", 10518, "ANALOG", "%"),
    ("SOH", 10519, "ANALOG", "%"),
    ("P_SETPOINT", 10530, "ANALOG", "kW"),
    ("IDC", 10531, "ANALOG", "A"),
    ("P", 10532, "ANALOG", "kW"),
    ("Q", 10533, "ANALOG", "kVAR"),
    ("Q_SETPOINT", 10534, "ANALOG", "kVAR"),
    ("VDC", 10535, "ANALOG", "V"),
    ("MAX_CHARGE_POWER", 10538, "ANALOG", "kW"),
    ("MAX_DISCHARGE_POWER", 10539, "ANALOG", "kW"),
    ("OPER_CHARGE_STATUS", 10540, "BINARY", None),
    ("OPER_DISCHARGE_STATUS", 10541, "BINARY", None),
]


def invinity_points() -> list[DevicePointCreateRequest]:
    return [
        _point(name, address, "int16", point_class, unit=unit, scale=0.1)
        for name, address, point_class, unit in _INVINITY_POINTS
    ]


# ---------------------------------------------------------------------------
# Flywheel (Amber Kinetics), read directly: SunSpec 802 battery block, vendor system blocks and
# the inverter block at 30000
# ---------------------------------------------------------------------------

_NO_YES = {"0": "NO", "1": "YES"}

_SUNSPEC_CHARGE_STATE = {
    "1": "OFF",
    "2": "EMPTY",
    "3": "DISCHARGING",
    "4": "CHARGING",
    "5": "FULL",
    "6": "HOLDING",
    "7": "TESTING",
}
_SUNSPEC_BATTERY_STATE = {
    "1": "DISCONNECTED",
    "2": "INITIALIZING",
    "3": "CONNECTED",
    "4": "STANDBY",
    "5": "SOC_PROTECTION",
    "6": "SUSPENDING",
    "99": "FAULT",
}
_SUNSPEC_BATTERY_EVENTS = {
    "0": "COMMUNICATION_ERROR",
    "1": "OVER_TEMP_ALARM",
    "2": "OVER_TEMP_WARNING",
    "3": "UNDER_TEMP_ALARM",
    "4": "UNDER_TEMP_WARNING",
    "5": "OVER_CHARGE_CURRENT_ALARM",
    "6": "OVER_CHARGE_CURRENT_WARNING",
    "7": "OVER_DISCHARGE_CURRENT_ALARM",
    "8": "OVER_DISCHARGE_CURRENT_WARNING",
    "9": "OVER_VOLT_ALARM",
    "10": "OVER_VOLT_WARNING",
    "11": "UNDER_VOLT_ALARM",
    "12": "UNDER_VOLT_WARNING",
    "13": "UNDER_SOC_MIN_ALARM",
    "14": "UNDER_SOC_MIN_WARNING",
    "15": "OVER_SOC_MAX_ALARM",
    "16": "OVER_SOC_MAX_WARNING",
    "17": "VOLTAGE_IMBALANCE_WARNING",
    "18": "TEMPERATURE_IMBALANCE_ALARM",
    "19": "TEMPERATURE_IMBALANCE_WARNING",
    "20": "CONTACTOR_ERROR",
    "21": "FAN_ERROR",
    "22": "GROUND_FAULT",
    "23": "OPEN_DOOR_ERROR",
    "24": "CURRENT_IMBALANCE_WARNING",
    "25": "OTHER_ALARM",
    "26": "OTHER_WARNING",
    "28": "CONFIGURATION_ALARM",
    "29": "CONFIGURATION_WARNING",
}


def flywheel_points() -> list[DevicePointCreateRequest]:
    return [
        # Inverter (AC port and flywheel DC port)
        _analog("AC_VOLTAGE", 30002, "V", 1),
        _analog("AC_CURRENT", 30003, "A", 1),
        _analog("FREQ", 30004, "Hz", 1),
        _analog("P", 30005, "kW", 1, "int32"),
        _analog("Q", 30007, "kVAR", 1, "int32"),
        _analog("PORT_VOLTAGE", 30009, "V", 1),
        _analog("PORT_CURRENT", 30010, "A", 1),
        _analog("PORT_POWER", 30011, "kW", 1, "int32"),
        _point("OPERATION_STATE", 30013, "uint16", "BINARY"),
        _point("COMMS_HEALTH", 30014, "uint16", "BINARY"),
        _point("CONTROL_METHOD", 30015, "uint16", "BINARY"),
        _analog("P_SETPOINT", 30016, "kW", 1, "int32"),
        _analog("Q_SETPOINT", 30018, "kVAR", 1, "int32"),
        _point("INVERTER_CRITICAL_EVENTS", 30054, "uint32", "ALARM", severity="HIGH"),
        _analog("PF", 30060, None, 1),
        # Storage (SunSpec 802 battery)
        _analog("SOC", 108, "%", 1),
        _analog("SOH", 110, "%", 1),
        _point("CHARGE_STATE", 113, "enum16", "BINARY", enum_labels=_SUNSPEC_CHARGE_STATE),
        _point("LOC_REM_CTL", 114, "enum16", "BINARY", enum_labels={"0": "REMOTE", "1": "LOCAL"}),
        _point("STATE", 119, "enum16", "BINARY", enum_labels=_SUNSPEC_BATTERY_STATE),
        _point("BATTERY_EVENTS", 123, "bitfield32", "ALARM", bit_labels=_SUNSPEC_BATTERY_EVENTS),
        # Vendor system blocks
        _analog("ROTOR_FREQ", 202, "Hz", 1),
        _analog("AVAILABLE_ENERGY", 222, "kWh", 1),
        _analog("MAX_CHARGE", 301, "kW", 1),
        _analog("MAX_DISCHARGE", 303, "kW", 1),
        _analog("FLYWHEELS_ACTIVE", 603, None, 1, "uint16"),
        _analog("FLYWHEELS_FAULTED", 607, None, 1, "uint16"),
        _point("CONTROL_LOCKOUT", 649, "enum16", "BINARY", enum_labels=_NO_YES),
        _point(
            "CRITICAL_FAULT_LOCKOUT", 650, "enum16", "ALARM", severity="HIGH", enum_labels=_NO_YES
        ),
        _point("UNCLEARED_FAULTS", 651, "enum16", "ALARM", severity="MEDIUM", enum_labels=_NO_YES),
        _point("FLYWHEEL_CRITICAL_EVENTS", 888, "uint32", "ALARM", severity="HIGH"),
        _analog("ENERGY_DISCHARGED", 1100, "kWh", 1, "uint32"),
        _analog("ENERGY_CHARGED", 1102, "kWh", 1, "uint32"),
    ]


# ---------------------------------------------------------------------------
# Devices
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RicuDevice:
    name: str
    type: DeviceType
    vendor: str
    model: str
    points: Callable[[], list[DevicePointCreateRequest]]
    # STANDARDIZED point -> (NATIVE source point on the same device, unit)
    links: dict[str, tuple[str, str | None]]
    direct_host: str | None = None  # None = read from the aggregator


def _cet_devices(number: int, blocks: CetBlocks, battery: str) -> list[RicuDevice]:
    return [
        RicuDevice(
            f"CE+T {number} Port 1 – AC Grid",
            "INVERTER",
            "CE+T",
            "Multiport converter",
            lambda: cet_ac_points(blocks),
            {"INVERTER_ACTIVE_POWER": ("P", "W"), "INVERTER_STATUS": ("OFFLINE", None)},
        ),
        RicuDevice(
            f"CE+T {number} Port 2 – {battery}",
            "BESS",
            "CE+T",
            "Multiport converter",
            lambda: cet_battery_points(blocks),
            # BESS_ACTIVE_POWER stays unlinked: the EOS device reports the battery's power.
            {"BESS_STATUS": ("MODE_IDLE", None)},
        ),
        RicuDevice(
            f"CE+T {number} Port 3 – PV",
            "PV",
            "CE+T",
            "Multiport converter",
            lambda: cet_pv_points(blocks),
            {
                "PV_ACTIVE_POWER": ("P", "W"),
                "PV_DC_CURRENT": ("I", "A"),
                "PV_STATUS": ("MODE_MPPT", None),
            },
        ),
    ]


def _relay(name: str, base: int) -> RicuDevice:
    return RicuDevice(name, "RELAY", "SEL", "SEL-751", lambda: relay_points(base), {})


def _eos(name: str, offset: int) -> RicuDevice:
    return RicuDevice(
        name,
        "BESS",
        "EOS Energy",
        "Zinc battery",
        lambda: eos_points(offset),
        {
            "BESS_ACTIVE_POWER": ("BLOCK_POWER", "kW"),
            "BESS_STATE_OF_CHARGE": ("SOC", "%"),
            "BESS_STATUS": ("BLOCK_STATUS", None),
        },
    )


RICU_DEVICES: list[RicuDevice] = [
    _relay("Relay M – Main", 1400),
    _relay("Relay 1 – Delta/Invinity", 1420),
    _relay("Relay 2 – Solar", 1440),
    _relay("Relay 3 – Panel BATT 1", 1460),
    _relay("Relay 4 – Panel CAP 1", 1480),
    *_cet_devices(3, CET_3, "EOS 1"),
    *_cet_devices(4, CET_4, "EOS 2"),
    _eos("EOS 1", 0),
    _eos("EOS 2", EOS_2_OFFSET),
    RicuDevice(
        "Invinity 1",
        "BESS",
        "Invinity Energy Systems",
        "Flow battery",
        invinity_points,
        {"BESS_ACTIVE_POWER": ("P", "kW"), "BESS_STATE_OF_CHARGE": ("SOC", "%")},
    ),
    RicuDevice(
        "Flywheel",
        "ES",
        "Amber Kinetics",
        "Flywheel",
        flywheel_points,
        {
            "ES_ACTIVE_POWER": ("P", "kW"),
            "ES_REACTIVE_POWER": ("Q", "kVAR"),
            "ES_STATUS": ("STATE", None),
        },
        direct_host=FLYWHEEL_HOST,
    ),
]


def build_device(device: RicuDevice) -> SeedDevice:
    direct = device.direct_host is not None
    return SeedDevice(
        site_name=SITE_NAME,
        device=DeviceCreateRequest(
            name=device.name,
            type=device.type,
            protocol="Modbus",
            vendor=device.vendor,
            model=device.model,
            # An aggregator device's host is the RTAC; the poller reads it at the site's cloud link.
            host=device.direct_host if device.direct_host is not None else AGGREGATOR_HOST,
            port=MODBUS_PORT,
            server_address=FLYWHEEL_UNIT_ID if direct else RTAC_UNIT_ID,
            poll_enabled=True,
            read_from_aggregator=not direct,
            modbus_address_mode=MODBUS_ADDRESS_MODE,
        ),
    )


def point_links(point_id: PointIdResolver) -> list[SeedPointLink]:
    return [
        SeedPointLink(
            device_name=device.name,
            point_name=standardized_point,
            link=StandardizedPointLinkRequest(
                source_point_id=point_id(device.name, source_point), unit=unit, scale_factor=1.0
            ),
        )
        for device in RICU_DEVICES
        for standardized_point, (source_point, unit) in device.links.items()
    ]


def ricu_seed_data() -> SeedData:
    """The RICU site as one seed bundle: the site, its cloud link, 15 devices, their NATIVE points
    and standardized point links."""
    return SeedData(
        sites=[SITE],
        devices=[build_device(device) for device in RICU_DEVICES],
        device_points={device.name: device.points() for device in RICU_DEVICES},
        point_links=point_links,
        cloud_links={SITE_NAME: CLOUD_LINK},
    )
