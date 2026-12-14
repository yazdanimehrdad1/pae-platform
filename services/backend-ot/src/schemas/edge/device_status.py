"""What an edge collector reports about reading each device, and how the UI sees it."""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from constants.edge import EDGE_STATUS_MAX_DEVICES_PER_REPORT

EdgeDeviceReadState = Literal["ok", "partial", "failing"]


class EdgeDeviceStatus(BaseModel):
    """How the box last read one device of its plan."""

    device_id: int = Field(..., ge=1)
    state: EdgeDeviceReadState = Field(
        ..., description="ok = every scan range read; partial = some failed; failing = none read"
    )
    checked_at: AwareDatetime = Field(..., description="When the box last tried to read it (its clock)")
    last_ok_at: AwareDatetime | None = Field(
        None, description="When the box last read it completely; null = not since the box started"
    )
    error: str | None = Field(None, max_length=500, description="The latest read error, when the state isn't ok")


class EdgeStatusReport(BaseModel):
    """The box's periodic report: sent even when nothing can be read, which uploads can't show."""

    fingerprint: str = Field(..., min_length=1, max_length=64, description="The plan fingerprint the box holds")
    queue_depth: int = Field(..., ge=0, description="Batches waiting in the box's queue")
    devices: list[EdgeDeviceStatus] = Field(..., max_length=EDGE_STATUS_MAX_DEVICES_PER_REPORT)


class EdgeStatusResult(BaseModel):
    """What was kept; devices no longer in the plan are dropped."""

    rejected_device_ids: list[int] = Field(..., description="Devices not in the current plan; their status was dropped")
    fingerprint: str = Field(..., description="The current fingerprint: when it differs from the box's, fetch the plan")


class EdgeDeviceHealth(BaseModel):
    """A device's read health as its site's box last reported it."""

    device_id: int
    device_name: str
    state: EdgeDeviceReadState
    checked_at: datetime
    last_ok_at: datetime | None
    error: str | None
    reported_at: datetime = Field(..., description="When backend-ot received the report")
