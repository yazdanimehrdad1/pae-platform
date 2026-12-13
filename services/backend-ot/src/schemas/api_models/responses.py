"""API response models."""

from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field

from schemas.api_models.requests import Coordinates, DeviceScanRanges, Location
from schemas.api_models.single_line_diagram import SiteSld
from schemas.api_models.types import AcquisitionMode, DeviceType, PointClass, Severity
from schemas.api_models.virtual_points import VirtualPointDefinition


class LivenessResponse(BaseModel):
    """GET /healthz: the process is up. Served without a login, so it carries no configuration."""
    ok: bool
    detail: str | None = None


class HealthResponse(BaseModel):
    """Response model for the Modbus health check (GET /health_modbus_client)."""
    ok: bool
    host: str
    port: int
    device_id: int = Field(..., description="Modbus unit/slave ID")
    detail: str | None = None


class DeviceListItem(BaseModel):
    """Response model for device data in list views."""
    device_id: int = Field(..., description="Device ID")
    site_id: int = Field(..., description="Site ID (4-digit number)")
    name: str = Field(..., description="Device name")
    type: str = Field(..., description="Device type")
    protocol: str = Field(..., description="Communication protocol")
    vendor: str | None = Field(None, description="Device vendor")
    model: str | None = Field(None, description="Device model")
    host: str = Field(..., description="Device hostname or IP address")
    port: int = Field(..., description="Device port")
    timeout: float | None = Field(default=None, description="Optional timeout (seconds)")
    server_address: int = Field(..., description="Server address")
    description: str | None = Field(None, description="Device description")
    poll_enabled: bool = Field(True, description="Whether polling is enabled for this device")
    read_from_aggregator: bool = Field(True, description="Whether to read from edge aggregator")
    scan_ranges: DeviceScanRanges | None = Field(None, description="Auto-computed or manually locked scan ranges")
    scan_ranges_locked: bool = Field(False, description="Whether scan ranges are locked against auto-recompute")
    modbus_address_mode: str = Field("zero_based", description="zero_based or one_based — controls pymodbus address offset")
    created_at: datetime = Field(..., description="Timestamp when device was created")
    updated_at: datetime = Field(..., description="Timestamp when device was last updated")
    deleted_at: datetime | None = Field(None, description="Soft-delete timestamp; null means active")

    model_config = {
        "from_attributes": True,
    }


class DeviceDeleteResponse(BaseModel):
    """Response model for a deleted device."""
    device_id: int = Field(..., description="Deleted device ID")
    site_id: int = Field(..., description="Site ID for the deleted device")
    mode: Literal["soft", "hard"] = Field(..., description="soft: device_id preserved and restorable; hard: permanently removed")


class DevicePointsCategoryGrouped(BaseModel):
    """Device points grouped by category."""
    standardized: list["DevicePointResponse"] = Field(default_factory=list)
    native: list["DevicePointResponse"] = Field(default_factory=list)
    virtual: list["DevicePointResponse"] = Field(default_factory=list)


# Backwards-compatible alias
DevicePoints = DevicePointsCategoryGrouped


class DeviceWithPoints(DeviceListItem):
    """Device response with its device points grouped by category."""
    points: DevicePointsCategoryGrouped = Field(default_factory=DevicePointsCategoryGrouped)


class SiteResponse(BaseModel):
    """Response model for site data."""
    site_id: int = Field(..., description="Site ID (4-digit number)")
    client_id: str = Field(..., description="Client identifier")
    name: str = Field(..., description="Site name")
    location: Location | None = Field(None, description="Site location details")
    operator: str = Field(..., description="Site operator")
    capacity: str = Field(..., description="Site capacity")
    device_count: int = Field(..., description="Number of devices at this site")
    description: str | None = Field(None, description="Site description")
    coordinates: Coordinates | None = Field(None, description="Geographic coordinates")
    profile: str | None = Field(
        None, description="Site profile key selecting the site's endpoints, unique per site; null if the site has no site-specific code"
    )
    timezone: str = Field(
        "UTC", description="IANA time zone of the site (e.g. 'America/Los_Angeles'); local days and report schedules resolve in it"
    )
    acquisition_mode: AcquisitionMode = Field(
        "cloud",
        description="Where the site's readings come from: 'cloud' (backend-ot polls the site) or 'edge' (an edge collector on site pushes them)",
    )
    created_at: datetime = Field(..., description="Timestamp when site was created")
    updated_at: datetime = Field(..., description="Timestamp when site was last updated")
    last_update: datetime = Field(..., description="Timestamp of last update")
    deleted_at: datetime | None = Field(None, description="Soft-delete timestamp; null means active")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }


class SiteDeleteResponse(BaseModel):
    """Response model for a deleted site."""
    site_id: int = Field(..., description="Deleted site ID")
    mode: Literal["soft", "hard"] = Field(..., description="soft: site_id preserved and restorable; hard: permanently removed")


class SiteComprehensiveResponse(BaseModel):
    """Comprehensive site response with devices and their categorized points."""
    site_id: int = Field(..., description="Site ID (4-digit number)")
    client_id: str = Field(..., description="Client identifier")
    name: str = Field(..., description="Site name")
    location: Location | None = Field(None, description="Site location details")
    operator: str = Field(..., description="Site operator")
    capacity: str = Field(..., description="Site capacity")
    device_count: int = Field(..., description="Number of devices at this site")
    description: str | None = Field(None, description="Site description")
    coordinates: Coordinates | None = Field(None, description="Geographic coordinates")
    devices: list[DeviceWithPoints] = Field(default_factory=list, description="Devices with categorized points")
    created_at: datetime = Field(..., description="Timestamp when site was created")
    updated_at: datetime = Field(..., description="Timestamp when site was last updated")
    last_update: datetime = Field(..., description="Timestamp of last update")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }


class DevicePointResponse(BaseModel):
    """Response model for a device point."""
    id: int = Field(..., description="Primary key")
    site_id: int = Field(..., description="Site ID")
    device_id: int = Field(..., description="Device ID")
    name: str = Field(..., description="Point name")
    address: int = Field(..., description="Point address")
    size: int = Field(..., description="Point size")
    data_type: str = Field(..., description="Data type")
    scale_factor: float | None = Field(None, description="Scale factor")
    unit: str | None = Field(None, description="Unit")
    enum_detail: dict[str, str] | None = Field(None, description="Enum detail mapping")
    bitfield_detail: dict[str, str] | None = Field(None, description="Bitfield detail mapping")
    byte_order: str = Field("big", description="Byte order within each register: big or little")
    word_order: str = Field("msw_first", description="Word order for multi-register types")
    poll_kind: str | None = Field(None, description="Register type: holding, input, or coils")
    category: str = Field("NATIVE", description="Point category: NATIVE, STANDARDIZED, or VIRTUAL")
    point_class: PointClass | None = Field(
        None,
        alias="class",
        description="Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)",
    )
    severity: Severity | None = Field(None, description="Severity: HIGH, MEDIUM or LOW")
    virtual_definition: VirtualPointDefinition | None = Field(
        None, description="VIRTUAL points only: how the value is computed from other points"
    )
    source_point_id: int | None = Field(
        None,
        description=(
            "STANDARDIZED points only: the NATIVE point on the same device whose readings this point "
            "shows (times scale_factor, in unit). Set with PUT .../{point_id}/link; null means unlinked"
        ),
    )
    record_enabled: bool = Field(
        True,
        description="Whether the poller stores this point's readings (NATIVE points only can be false)",
    )
    profile_point_key: str | None = Field(
        None,
        description=(
            "VIRTUAL points owned by the site profile only: the key of the virtual point its profile.py "
            "declares. Its values are computed by the profile's code and stored every poll interval; it "
            "has no virtual_definition and can't be edited or deleted through the API (409)"
        ),
    )
    profile_point_description: str | None = Field(
        None,
        description=(
            "VIRTUAL points owned by the site profile only: what the profile's code computes, in "
            "place of a virtual_definition (from the declaration's description)"
        ),
    )
    deleted_at: datetime | None = Field(None, description="Soft-delete timestamp; null means active")

    model_config = {
        "from_attributes": True,
        # "class" on the wire (a Python keyword); ORM rows are read by the name point_class.
        "populate_by_name": True,
    }


class TimeseriesPoint(BaseModel):
    time: datetime = Field(validation_alias=AliasChoices("time", "timestamp"))
    value: float | None = Field(None, validation_alias=AliasChoices("value", "derived_value"))
    translated_value: str | dict[str, int] | None = None

    model_config = {"populate_by_name": True}


class PointTimeseries(BaseModel):
    id: int = Field(validation_alias=AliasChoices("id", "device_point_id"))
    name: str
    data_type: str
    unit: str | None = None
    count: int = 0
    enum_map: dict[str, str] | None = None
    bit_labels: list[str] | None = None
    point_class: PointClass | None = Field(None, alias="class")
    severity: Severity | None = None
    timeseries: list[TimeseriesPoint] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class PointLatest(BaseModel):
    id: int = Field(validation_alias=AliasChoices("id", "device_point_id"))
    name: str
    data_type: str
    unit: str | None = None
    time: datetime | None = Field(None, validation_alias=AliasChoices("time", "timestamp"))
    value: float | None = Field(None, validation_alias=AliasChoices("value", "derived_value"))
    translated_value: str | dict[str, int] | None = None
    point_class: PointClass | None = Field(None, alias="class")
    severity: Severity | None = None

    model_config = {"populate_by_name": True}


class TimeseriesMeta(BaseModel):
    site_id: int
    device_id: int
    # Defaulted: the route serializes with response_model_exclude_none, so an unfiltered
    # request omits point_ids entirely.
    point_ids: list[int] | None = None
    total_count: int
    start_time: datetime | None = None
    end_time: datetime | None = None


class LatestMeta(BaseModel):
    site_id: int
    device_id: int
    point_ids: list[int] | None = None  # omitted when unfiltered (exclude_none)
    total_count: int


class TimeseriesResponse(BaseModel):
    meta: TimeseriesMeta
    readings: dict[str, PointTimeseries]


class LatestResponse(BaseModel):
    meta: LatestMeta
    readings: dict[str, PointLatest]


class ReachabilityProbe(BaseModel):
    """One Modbus TCP connect attempt against a single host:port."""
    host: str
    port: int
    reachable: bool
    latency_ms: float | None = None
    error: str | None = None


class DeviceHealthStatus(BaseModel):
    """Reachability of a device. The top-level host/port/reachable/latency_ms/error describe the
    path the poller reads through (the aggregator when read_from_aggregator, else the device);
    `aggregator` and `device` hold both probes."""
    device_id: int
    name: str
    host: str
    port: int
    read_from_aggregator: bool
    poll_enabled: bool
    reachable: bool
    latency_ms: float | None = None
    error: str | None = None
    aggregator: ReachabilityProbe = Field(..., description="Probe of the site aggregator")
    device: ReachabilityProbe = Field(..., description="Probe of the device's own host/port")


class SiteDevicesHealthResponse(BaseModel):
    site_id: int
    total: int
    reachable: int
    unreachable: int
    devices: list[DeviceHealthStatus]


class SiteSldResponse(BaseModel):
    """A site's stored single line diagram."""

    site_id: int
    revision: int = Field(..., description="Increments on every save; send it back to replace this diagram")
    created_at: datetime
    updated_at: datetime
    sld: SiteSld


class PvArrayConfigResponse(BaseModel):
    """The PV array behind a PV or INVERTER device."""

    device_id: int
    site_id: int
    device_name: str
    device_type: DeviceType
    tilt_deg: float = Field(..., description="Module tilt from horizontal, degrees (0 = flat)")
    azimuth_deg: float = Field(..., description="Direction the modules face, degrees clockwise from north (180 = south)")
    dc_capacity_kw: float = Field(..., description="DC nameplate of the array, kW (kWp)")
    ac_capacity_kw: float = Field(..., description="AC limit of the inverter(s) feeding this array, kW")
    system_loss_pct: float = Field(..., description="Lumped system losses, percent")
    temp_coefficient_pct_per_c: float = Field(..., description="Module power temperature coefficient, percent per degC")
    created_at: datetime
    updated_at: datetime


class PointsCsvProblem(BaseModel):
    """One problem with an imported points CSV."""

    line: int | None = Field(
        None, description="Line in the file (1 = the header); null for the whole file"
    )
    column: str | None = Field(None, description="The CSV column, when the problem is one cell")
    message: str


class PointsCsvChange(BaseModel):
    """A point the import updates, and which of its CSV columns change."""

    name: str
    fields: list[str] = Field(
        ..., description='Changed CSV columns; "restored" when it was deleted'
    )


class PointsCsvImportResult(BaseModel):
    """What a points CSV import does (dry run) or did (applied)."""

    applied: bool = Field(..., description="False for a dry run (nothing written)")
    created: list[str] = Field(..., description="New point names")
    updated: list[PointsCsvChange]
    unchanged: list[str]
    missing: list[str] = Field(
        ...,
        description="The device's NATIVE points that aren't in the file (deleted with delete_missing)",
    )
    deleted: list[str] = Field(..., description="Points soft-deleted by this import (applied only)")
    errors: list[PointsCsvProblem] = Field(
        ..., description="Problems in the file; an import with any applies nothing"
    )
