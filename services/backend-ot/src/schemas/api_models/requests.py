"""API request models."""

import ipaddress
import re
from typing import Literal, Optional

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from helpers.common.date_time import TimeRange, resolve_timezone
from schemas.api_models.single_line_diagram import SiteSld
from schemas.api_models.types import (
    AcquisitionMode,
    DataType,
    DeviceType,
    PointClass,
    Severity,
    register_size,
)
from schemas.api_models.virtual_points import VirtualPointDefinition


def _normalize_device_type(device_type: object) -> object:
    """Accept any casing for device type; canonical storage form is UPPERCASE."""
    return device_type.upper() if isinstance(device_type, str) else device_type


# One hostname label: letters, digits, '-' and '_' (Docker names), not starting or ending with '-'.
_HOSTNAME_LABEL = re.compile(r"^(?!-)[A-Za-z0-9_-]{1,63}(?<!-)$")


def _validate_device_host(host: str | None) -> str | None:
    """A device host must be an IP address (v4 or v6) or a hostname (RFC 1123 labels).

    The poller and /healthz/site open TCP connections to it, so free text (URLs, spaces,
    'host:port') is rejected up front instead of failing on every poll.
    """
    if host is None:
        return None
    host = host.strip()
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    labels = host.rstrip(".").split(".")
    if len(host) <= 253 and all(_HOSTNAME_LABEL.match(label) for label in labels):
        return host
    raise ValueError("host must be an IP address or a hostname (e.g. 10.0.0.5 or rtac-1.site.local)")


def _normalize_uppercase(value: object) -> object:
    """Accept any casing for an UPPERCASE enum value (e.g. point class, severity)."""
    return value.upper() if isinstance(value, str) else value


def _canonical_timezone(timezone_name: str | None) -> str | None:
    """Store a site time zone as its canonical IANA name ('pt' and 'PDT' become 'America/Los_Angeles')."""
    return resolve_timezone(timezone_name).key if timezone_name is not None else None


def _canonical_timezone_or_utc(timezone_name: str | None) -> str:
    """A new site's time zone: the canonical name, or UTC when omitted."""
    return _canonical_timezone(timezone_name) or "UTC"


SITE_TIMEZONE_DESCRIPTION = (
    "IANA time zone of the site (e.g. 'America/Los_Angeles'); local days and report schedules "
    "resolve in it. Case-insensitive, US shorthands such as 'PT' accepted; stored canonical"
)

ACQUISITION_MODE_DESCRIPTION = (
    "Where the site's readings come from: 'cloud' (backend-ot polls the site's Modbus devices) "
    "or 'edge' (an edge collector on site pushes them; the cloud poller skips the site)"
)


class Coordinates(BaseModel):
    """Coordinates model for site location."""
    lat: float = Field(..., description="Latitude")
    lng: float = Field(..., description="Longitude")
    elevation_m: float | None = Field(
        None, ge=-500, le=9000, description="Elevation above sea level, meters; omit if unknown"
    )


class Location(BaseModel):
    """Location model for site address details."""
    street: str = Field(..., min_length=1, max_length=255, description="Street address")
    city: str = Field(..., description="City")
    state: str = Field(..., description="State/province")
    zip_code: int = Field(..., ge=0, description="Zip/postal code")


class DeviceCreateRequest(BaseModel):
    """Request model for creating a new device."""
    name: str = Field(..., min_length=1, max_length=255, description="Unique device name/identifier")
    type: DeviceType = Field(
        ..., description="Device type. Case-insensitive on input; stored uppercase."
    )
    protocol: Literal["Modbus", "DNP"] = Field(
        default="Modbus", description="Communication protocol"
    )
    vendor: str | None = Field(default=None, max_length=255, description="Device vendor")
    model: str | None = Field(default=None, max_length=255, description="Device model")
    host: str = Field(..., min_length=1, max_length=255, description="Device hostname or IP address")
    port: int = Field(default=502, ge=1, le=65535, description="Device port (default: 502)")
    timeout: float | None = Field(
        default=None, gt=0, description="Optional timeout (seconds); must be > 0, unset = MODBUS_TIMEOUT_S"
    )
    server_address: int = Field(
        default=1, ge=1, le=255, description="Modbus unit id, 1-255 (default: 1)"
    )
    description: str | None = Field(default=None, description="Optional device description")
    poll_enabled: bool = Field(True, description="Whether polling is enabled for this device")
    read_from_aggregator: bool = Field(True, description="Whether to read from edge aggregator")
    modbus_address_mode: Literal["zero_based", "one_based"] = Field(
        "zero_based",
        description="zero_based: use addresses as-is; one_based: subtract 1 before sending to pymodbus (for devices whose docs use 1-based numbering)"
    )
    scan_ranges: Optional["DeviceScanRanges"] = Field(None, description="Initial scan ranges (optional)")

    _normalize_type = field_validator("type", mode="before")(_normalize_device_type)
    _validate_host = field_validator("host")(_validate_device_host)


class DeviceUpdate(BaseModel):
    """Request model for updating a device."""
    name: str | None = Field(None, min_length=1, max_length=255, description="Device name/identifier")
    type: DeviceType | None = Field(
        None, description="Device type. Case-insensitive on input; stored uppercase."
    )
    protocol: Literal["Modbus", "DNP"] | None = Field(
        None, description="Communication protocol"
    )
    vendor: str | None = Field(None, max_length=255, description="Device vendor")
    model: str | None = Field(None, description="Device model")
    host: str | None = Field(
        None, min_length=1, max_length=255, description="Device hostname or IP address"
    )
    port: int | None = Field(None, ge=1, le=65535, description="Device port")
    timeout: float | None = Field(
        default=None, gt=0, description="Optional timeout (seconds); must be > 0, unset = MODBUS_TIMEOUT_S"
    )
    server_address: int | None = Field(None, ge=1, le=255, description="Modbus unit id, 1-255")
    description: str | None = Field(None, description="Device description")
    poll_enabled: bool | None = Field(None, description="Whether polling is enabled for this device")
    read_from_aggregator: bool | None = Field(
        None, description="Whether to read from edge aggregator"
    )
    modbus_address_mode: Literal["zero_based", "one_based"] | None = Field(
        None,
        description="zero_based: use addresses as-is; one_based: subtract 1 before sending to pymodbus"
    )
    scan_ranges: Optional["DeviceScanRanges"] = Field(None, description="Updated scan ranges (does not lock)")

    _normalize_type = field_validator("type", mode="before")(_normalize_device_type)
    _validate_host = field_validator("host")(_validate_device_host)


class SiteCreateRequest(BaseModel):
    """Request model for creating a new site."""
    client_id: str = Field(..., min_length=1, max_length=255, description="Client identifier")
    name: str = Field(..., min_length=1, max_length=255, description="Site name")
    location: Location = Field(..., description="Site location details")
    operator: str = Field(..., min_length=1, max_length=255, description="Site operator")
    capacity: str = Field(..., min_length=1, max_length=255, description="Site capacity")
    description: str | None = Field(default=None, description="Optional site description")
    coordinates: Coordinates | None = Field(
        default=None, description="Geographic coordinates"
    )
    profile: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Site profile key selecting the site's endpoints (e.g. 'alpha_solar'); a profile belongs to at most one site. Omit for a site without site-specific code",
    )
    # Optional on the wire (generated clients would otherwise require it); always set once validated.
    timezone: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        validate_default=True,
        description=f"{SITE_TIMEZONE_DESCRIPTION}. Omit for UTC",
    )
    acquisition_mode: AcquisitionMode = Field(default="cloud", description=ACQUISITION_MODE_DESCRIPTION)

    _normalize_timezone = field_validator("timezone")(_canonical_timezone_or_utc)


class SiteUpdateRequest(BaseModel):
    """Request model for updating a site."""
    client_id: str | None = Field(
        None, min_length=1, max_length=255, description="Client identifier"
    )
    name: str | None = Field(None, min_length=1, max_length=255, description="Site name")
    location: Location | None = Field(None, description="Site location details")
    operator: str | None = Field(None, description="Site operator")
    capacity: str | None = Field(None, min_length=1, max_length=255, description="Site capacity")
    description: str | None = Field(None, description="Site description")
    coordinates: Coordinates | None = Field(None, description="Geographic coordinates")
    profile: str | None = Field(
        None,
        min_length=1,
        max_length=64,
        description="Site profile key selecting the site's endpoints (e.g. 'alpha_solar'); a profile belongs to at most one site. Omit to keep the current one; null removes it",
    )
    timezone: str | None = Field(
        None, min_length=1, max_length=64, description=f"{SITE_TIMEZONE_DESCRIPTION}. Omit (or null) to keep the current one"
    )
    acquisition_mode: AcquisitionMode | None = Field(
        None, description=f"{ACQUISITION_MODE_DESCRIPTION}. Omit (or null) to keep the current one"
    )

    _normalize_timezone = field_validator("timezone")(_canonical_timezone)


class RegisterRange(BaseModel):
    """A single Modbus read window."""
    start_index: int = Field(..., ge=0, le=65535)
    count: int = Field(..., ge=1)


class DeviceScanRanges(BaseModel):
    """Scan ranges categorized by register type."""
    holding: list[RegisterRange] = Field(default_factory=list)
    input: list[RegisterRange] = Field(default_factory=list)
    coils: list[RegisterRange] = Field(default_factory=list)


class DevicePointCreateRequest(BaseModel):
    """Request model for creating a device point directly (Config-free)."""
    name: str = Field(..., min_length=1, max_length=255)
    poll_kind: Literal["holding", "input", "coils"] | None = None
    address: int | None = Field(None, ge=0, le=65535)
    size: int = Field(..., ge=1)
    data_type: DataType = Field(
        ...,
        description="Register interpretation. Width is encoded in the type (e.g. enum32, bitfield16); `size` must match register_size(data_type).",
    )
    scale_factor: float | None = None
    unit: str | None = None
    byte_order: str = "big"
    word_order: str = "msw_first"
    bitfield_detail: dict[str, str] | None = None
    enum_detail: dict[str, str] | None = None
    category: Literal["NATIVE", "STANDARDIZED", "VIRTUAL"] = "NATIVE"
    point_class: PointClass | None = Field(
        None,
        alias="class",
        description="Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)",
    )
    severity: Severity | None = Field(None, description="Severity: HIGH, MEDIUM or LOW")
    record_enabled: bool = Field(
        True,
        description="Whether the poller stores this point's readings. Only NATIVE points can be false. "
        "On a bulk upsert of an existing point, leaving it out keeps the current value",
    )

    # "class" on the wire (a Python keyword), point_class in code; accept either on input.
    model_config = ConfigDict(populate_by_name=True)

    _normalize_class_and_severity = field_validator("point_class", "severity", mode="before")(
        _normalize_uppercase
    )

    @model_validator(mode="after")
    def _check_size_matches_type(self) -> "DevicePointCreateRequest":
        expected = register_size(self.data_type)
        if self.size != expected:
            raise ValueError(
                f"data_type '{self.data_type}' requires size={expected}, got size={self.size}"
            )
        return self


class DevicePointUpdateRequest(BaseModel):
    """Request model for updating a device point."""
    name: str | None = Field(None, min_length=1, max_length=255)
    poll_kind: Literal["holding", "input", "coils"] | None = None
    address: int | None = Field(None, ge=0, le=65535)
    size: int | None = Field(None, ge=1)
    data_type: DataType | None = Field(
        None,
        description="Register interpretation. Width is encoded in the type (e.g. enum32, bitfield16); `size` must match register_size(data_type).",
    )
    scale_factor: float | None = None
    unit: str | None = None
    byte_order: str | None = None
    word_order: str | None = None
    bitfield_detail: dict[str, str] | None = None
    enum_detail: dict[str, str] | None = None
    point_class: PointClass | None = Field(
        None,
        alias="class",
        description="Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)",
    )
    severity: Severity | None = Field(None, description="Severity: HIGH, MEDIUM or LOW")
    record_enabled: bool | None = Field(
        None,
        description="Whether the poller stores this point's readings. Only NATIVE points can be false; "
        "turning it off is refused (409) while a standardized link, virtual point or user alarm reads the point",
    )

    # "class" on the wire (a Python keyword), point_class in code; accept either on input.
    model_config = ConfigDict(populate_by_name=True)

    _normalize_class_and_severity = field_validator("point_class", "severity", mode="before")(
        _normalize_uppercase
    )

    @model_validator(mode="after")
    def _check_size_matches_type(self) -> "DevicePointUpdateRequest":
        # Partial updates can only be validated here when both are supplied; the mixed
        # case (one field set) is enforced against effective values in the CRUD layer.
        if self.data_type is not None and self.size is not None:
            expected = register_size(self.data_type)
            if self.size != expected:
                raise ValueError(
                    f"data_type '{self.data_type}' requires size={expected}, got size={self.size}"
                )
        return self


class DevicePointsBulkRequest(BaseModel):
    """Bulk upsert: create new points and update existing ones (matched by name) in one call."""
    points: list[DevicePointCreateRequest] = Field(..., min_length=1)


class VirtualPointCreateRequest(BaseModel):
    """Create a VIRTUAL point. The server derives data_type/size from the definition's kind
    (condition → enum16 with enum_detail from the case labels, calculation → float32)."""
    name: str = Field(..., min_length=1, max_length=255)
    unit: str | None = Field(None, max_length=50)
    point_class: PointClass | None = Field(
        None,
        alias="class",
        description="Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)",
    )
    severity: Severity | None = Field(None, description="Severity: HIGH, MEDIUM or LOW")
    definition: VirtualPointDefinition = Field(
        ..., description="How the value is computed from other points on the site (computed on read, not stored)"
    )

    model_config = ConfigDict(populate_by_name=True)

    _normalize_class_and_severity = field_validator("point_class", "severity", mode="before")(
        _normalize_uppercase
    )


class VirtualPointUpdateRequest(BaseModel):
    """Update a VIRTUAL point; omitted fields keep their value. A new definition may change the kind."""
    name: str | None = Field(None, min_length=1, max_length=255)
    unit: str | None = Field(None, max_length=50)
    point_class: PointClass | None = Field(
        None,
        alias="class",
        description="Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)",
    )
    severity: Severity | None = Field(None, description="Severity: HIGH, MEDIUM or LOW")
    definition: VirtualPointDefinition | None = None

    model_config = ConfigDict(populate_by_name=True)

    _normalize_class_and_severity = field_validator("point_class", "severity", mode="before")(
        _normalize_uppercase
    )


class StandardizedPointLinkRequest(BaseModel):
    """Link a STANDARDIZED point to the NATIVE point on its device whose readings it shows."""
    source_point_id: int = Field(
        ...,
        description="An active NATIVE point on the same device, recorded or not (one that isn't recorded shows no readings until its recording is turned on)",
    )
    unit: str | None = Field(None, max_length=50, description="Unit of the standardized point's values, any text, e.g. 'kW'")
    scale_factor: float = Field(
        1.0,
        allow_inf_nan=False,
        description="Source value x scale_factor = the standardized value; any finite number the user chooses",
    )


class SiteSldUpsertRequest(BaseModel):
    """Create or replace a site's single line diagram."""

    model_config = ConfigDict(extra="forbid")

    sld: SiteSld = Field(..., description="The whole diagram; it replaces the stored one")
    revision: int | None = Field(
        None,
        ge=1,
        description="The revision being replaced, as last read (409 if it is no longer current). Omit to create the site's first diagram",
    )


class PvArrayConfigUpsertRequest(BaseModel):
    """The PV array behind a PV or INVERTER device: orientation, ratings and losses."""

    model_config = ConfigDict(extra="forbid")

    tilt_deg: float = Field(..., ge=0, le=90, description="Module tilt from horizontal, degrees (0 = flat)")
    azimuth_deg: float = Field(
        ..., ge=0, lt=360, description="Direction the modules face, degrees clockwise from north (180 = south)"
    )
    dc_capacity_kw: float = Field(..., gt=0, description="DC nameplate of the array, kW (kWp)")
    ac_capacity_kw: float = Field(..., gt=0, description="AC limit of the inverter(s) feeding this array, kW")
    system_loss_pct: float = Field(
        14.0, ge=0, lt=100, description="Lumped system losses (soiling, wiring, mismatch, inverter), percent"
    )
    temp_coefficient_pct_per_c: float = Field(
        -0.35, ge=-2, le=0, description="Module power temperature coefficient, percent per degC (negative)"
    )


# A Historian export: at most this many trends (the Historian keeps 8), points per trend.
MAX_EXPORT_TRENDS = 8
MAX_EXPORT_POINTS_PER_TREND = 50


class HistorianExportTrend(BaseModel):
    """One trend of a Historian export: one CSV file, one column per point."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=100, description="The trend's name; it names its CSV file")
    point_ids: list[int] = Field(
        ...,
        min_length=1,
        max_length=MAX_EXPORT_POINTS_PER_TREND,
        description="Points of the site, one column each, in this order (a repeated id counts once)",
    )


class HistorianExportRequest(BaseModel):
    """What to export from the Historian: the window, and the trends (each one CSV file)."""

    model_config = ConfigDict(extra="forbid")

    trends: list[HistorianExportTrend] = Field(
        ...,
        min_length=1,
        max_length=MAX_EXPORT_TRENDS,
        description="One CSV per trend; several come in one zip file",
    )
    time_range: TimeRange | None = Field(
        None, description="Relative window ending now. Give it, or both start_time and end_time"
    )
    start_time: AwareDatetime | None = Field(None, description="Window start, with a UTC offset")
    end_time: AwareDatetime | None = Field(None, description="Window end, with a UTC offset")
    tz: str | None = Field(
        None, description="IANA time zone the timestamps are written in; default: the site's"
    )

    @field_validator("tz")
    @classmethod
    def _known_zone(cls, tz: str | None) -> str | None:
        return resolve_timezone(tz).key if tz else None

    @model_validator(mode="after")
    def _one_window(self) -> "HistorianExportRequest":
        has_bounds = self.start_time is not None or self.end_time is not None
        if self.time_range is not None and has_bounds:
            raise ValueError("give time_range or start_time/end_time, not both")
        if self.time_range is None and (self.start_time is None or self.end_time is None):
            raise ValueError("give time_range, or both start_time and end_time")
        if self.start_time is not None and self.end_time is not None and self.start_time >= self.end_time:
            raise ValueError("start_time must be before end_time")
        return self
