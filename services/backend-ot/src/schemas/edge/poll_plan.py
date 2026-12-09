"""What an edge collector reads: its site's poll plan, and the plan's fingerprint.

The plan is the handshake between backend-ot and the box: backend-ot owns the device point list, the
box only follows it. The plan holds the site's poll-enabled devices with their NATIVE points, each with
everything needed to read and decode it on site, and the box reports values against the point ids.
"""

from pydantic import BaseModel, Field

from schemas.api_models.requests import DeviceScanRanges

FINGERPRINT_DESCRIPTION = (
    "'<count>@<latest>': count = the plan's NATIVE points; latest = the newest updated_at among those "
    "points, their devices and the box's pairing, in UTC (e.g. '415@2026-12-08T14:03:22.123456Z'). "
    "Computed by backend-ot only: a box keeps it as given and compares it as a string."
)


class EdgePollPoint(BaseModel):
    """One NATIVE point: where its value is in the device's registers and how to decode it."""

    device_point_id: int = Field(..., description="The id a reading of this point is reported under")
    name: str
    address: int = Field(..., description="First register, in the device's address mode")
    size: int = Field(..., ge=1, description="Registers the value spans")
    data_type: str = Field(..., description="Decode type, e.g. uint16, int32, float32, bool")
    byte_order: str = Field(..., description="'little' is little-endian; any other value is big-endian")
    word_order: str = Field(..., description="'lsw_first' reverses the registers; any other value is msw_first")
    scale_factor: float | None = Field(None, description="Multiply the decoded number by this (null = 1)")
    record_enabled: bool = Field(..., description="false: read but never reported")


class EdgePollDevice(BaseModel):
    """One device to read on site, with the address the box reaches it at."""

    device_id: int
    name: str
    host: str = Field(..., description="Where the box reads this device: the site aggregator or the device itself")
    port: int = Field(..., ge=1, le=65535)
    server_address: int = Field(..., description="Modbus unit id")
    timeout: float | None = Field(None, description="Read timeout in seconds; null = the box's default")
    modbus_address_mode: str = Field(..., description="zero_based or one_based (one_based reads address - 1)")
    scan_ranges: DeviceScanRanges = Field(..., description="The register blocks to read; their values make one map")
    points: list[EdgePollPoint]


class EdgePollPlan(BaseModel):
    """Everything the paired box reads, and the fingerprint of this list."""

    site_id: int
    fingerprint: str = Field(..., description=FINGERPRINT_DESCRIPTION)
    devices: list[EdgePollDevice] = Field(
        ..., description="Poll-enabled devices with scan ranges and at least one NATIVE point"
    )


class EdgeFingerprintResponse(BaseModel):
    """The current fingerprint only: the box's cheap 'is my plan current?' check."""

    fingerprint: str = Field(..., description=FINGERPRINT_DESCRIPTION)
