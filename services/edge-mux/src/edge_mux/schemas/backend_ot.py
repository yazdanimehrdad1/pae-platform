"""backend-ot's /api/edge models, as this box reads and sends them."""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class _Mirror(BaseModel):
    model_config = ConfigDict(extra="ignore")


class RegisterRange(_Mirror):
    start_index: int = Field(..., ge=0, le=65535)
    count: int = Field(..., ge=1)


class DeviceScanRanges(_Mirror):
    holding: list[RegisterRange] = Field(default_factory=list)
    input: list[RegisterRange] = Field(default_factory=list)
    coils: list[RegisterRange] = Field(default_factory=list)


class EdgePollPoint(_Mirror):
    device_point_id: int
    name: str
    address: int
    size: int
    data_type: str
    byte_order: str
    word_order: str
    scale_factor: float | None = None
    record_enabled: bool


class EdgePollDevice(_Mirror):
    device_id: int
    name: str
    host: str
    port: int
    server_address: int
    timeout: float | None = None
    modbus_address_mode: str
    scan_ranges: DeviceScanRanges
    points: list[EdgePollPoint]


class EdgePollPlan(_Mirror):
    site_id: int
    fingerprint: str
    devices: list[EdgePollDevice]


class EdgeFingerprintResponse(_Mirror):
    fingerprint: str


class EdgePointValue(BaseModel):
    device_point_id: int
    value: float | None


class EdgeDeviceBatch(BaseModel):
    device_id: int
    timestamp: AwareDatetime
    readings: list[EdgePointValue]


class EdgeReadingsUpload(BaseModel):
    fingerprint: str
    queue_depth: int | None = None
    batches: list[EdgeDeviceBatch]


class EdgeReadingsResult(_Mirror):
    stored: int
    rejected_point_ids: list[int]
    rejected_batches: int
    fingerprint: str
    latest_timestamp: datetime | None = None


EdgeDeviceReadState = Literal["ok", "partial", "failing"]


class EdgeDeviceStatus(BaseModel):
    device_id: int
    state: EdgeDeviceReadState
    checked_at: AwareDatetime
    last_ok_at: AwareDatetime | None = None
    error: str | None = None


class EdgeStatusReport(BaseModel):
    fingerprint: str
    queue_depth: int
    devices: list[EdgeDeviceStatus]


class EdgeStatusResult(_Mirror):
    rejected_device_ids: list[int]
    fingerprint: str
