"""Internal Pydantic models for the polling pipeline (not exposed in the API)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.api_models import CloudLinkResponse, DevicePointResponse, DeviceWithPoints

PollKind = Literal["holding", "input", "coils"]


class RegisterMap(BaseModel):
    """Register address → raw value, returned from a Modbus read."""
    values: dict[int, int | bool] = Field(default_factory=dict)


class FailedScanRange(BaseModel):
    """A block of registers that was not read this cycle (start_index as the points name it)."""
    poll_kind: PollKind
    start_index: int
    count: int
    status_code: int
    error_message: str


class ModbusEndpoint(BaseModel):
    """One Modbus TCP server: what a lane reads and what the endpoint gate counts sessions on."""
    model_config = ConfigDict(frozen=True)

    host: str
    port: int

    @property
    def label(self) -> str:
        return f"{self.host}:{self.port}"


class RegisterChunk(BaseModel):
    """One read request: at most MODBUS_MAX_REGISTERS_PER_READ registers of one kind."""
    poll_kind: PollKind
    start_index: int = Field(description="First register as the device's points name it")
    count: int
    request_address: int = Field(description="The address sent on the wire (start_index - 1 when one_based)")


class DeviceRead(BaseModel):
    """One device's reads in a lane, and the NATIVE points its registers decode into."""
    site_id: int
    site_name: str
    device_id: int
    device_name: str
    unit_id: int
    chunks: list[RegisterChunk]
    points: list[DevicePointResponse]


class EndpointLane(BaseModel):
    """Every read of one poll cycle at one endpoint, made over one connection, in order."""
    endpoint: ModbusEndpoint
    timeout_s: float
    devices: list[DeviceRead]


class SitePollInput(BaseModel):
    """A cloud-mode site as the poll cycle is planned from it."""
    site_id: int
    site_name: str
    devices: list[DeviceWithPoints]
    cloud_link: CloudLinkResponse | None = None


class DeviceReadResult(BaseModel):
    """What a lane read for one device: the registers it got and the chunks it did not."""
    device_id: int
    register_map: RegisterMap = Field(default_factory=RegisterMap)
    failed_ranges: list[FailedScanRange] = Field(default_factory=list)
    # A read was attempted and failed (it may have used a whole timeout): read it last next cycle.
    had_read_error: bool = False


class LaneResult(BaseModel):
    """One lane's cycle. connected=False: the endpoint refused the session; nothing was read."""
    endpoint: ModbusEndpoint
    connected: bool
    devices: list[DeviceReadResult]


class TimestampedValue(BaseModel):
    """One timestamped value of a point (a virtual point's input or its computed output)."""
    time: datetime
    value: float


class AlignedValues(BaseModel):
    """Several series' values at one aligned time (helpers.sampling.alignment): by key,
    the latest value at or before `time`, or None when there is none recent enough."""
    time: datetime
    values: dict[int, float | None]


class PointReading(BaseModel):
    """One reading of a point, with the point's metadata: a row of the readings queries
    (helpers.reads.device_points_readings). A computed virtual point reading has the same shape."""
    device_point_id: int
    register_address: int
    name: str
    data_type: str
    size: int
    unit: str | None = None
    scale_factor: float | None = None
    bitfield_detail: dict[str, str] | None = None
    enum_detail: dict[str, str] | None = None
    point_class: str | None = None
    severity: str | None = None
    # None only from the latest query: a point with no reading (or a virtual point without one).
    timestamp: datetime | None = None
    derived_value: float | None = None


class ExportColumn(BaseModel):
    """One point's column of a Historian export CSV: its header and its readings by time."""

    header: str
    values: dict[datetime, float | None]


class ExportFile(BaseModel):
    """One file of a Historian export: its name and its CSV text."""

    name: str
    content: str


class ExportDownload(BaseModel):
    """What a Historian export answers with: a CSV for one trend, a zip for several."""

    name: str
    media_type: str
    body: bytes
