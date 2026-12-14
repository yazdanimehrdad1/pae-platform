"""What an edge collector pushes: decoded readings by point id, with their source timestamps."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, Field

from constants.edge import EDGE_READINGS_MAX_BATCHES_PER_UPLOAD


class EdgePointValue(BaseModel):
    """One point's decoded value; null when the box could not read or decode it."""

    device_point_id: int = Field(..., ge=1)
    value: float | None


class EdgeDeviceBatch(BaseModel):
    """The readings of one device at one moment, as read on site."""

    device_id: int = Field(..., ge=1)
    timestamp: AwareDatetime = Field(..., description="When the box read the device (its clock, with offset)")
    readings: list[EdgePointValue] = Field(..., min_length=1)


class EdgeReadingsUpload(BaseModel):
    """Batches read with one poll plan, oldest first; the box sends its backlog in several uploads."""

    fingerprint: str = Field(..., min_length=1, max_length=64, description="The plan fingerprint these were read with")
    queue_depth: int | None = Field(None, ge=0, description="Batches still waiting in the box's queue after this upload")
    batches: list[EdgeDeviceBatch] = Field(..., min_length=1, max_length=EDGE_READINGS_MAX_BATCHES_PER_UPLOAD)


class EdgeReadingsResult(BaseModel):
    """What was stored. Rejected readings are dropped for good: the box doesn't resend them."""

    stored: int = Field(..., description="Readings stored (or already stored by an earlier upload)")
    rejected_point_ids: list[int] = Field(
        ..., description="Points no longer in the plan (deleted, moved or not NATIVE); their readings were dropped"
    )
    rejected_batches: int = Field(
        ..., description="Batches dropped whole: their device is no longer in the plan, or their time is in the future"
    )
    fingerprint: str = Field(..., description="The current fingerprint: when it differs from the box's, fetch the plan")
    latest_timestamp: datetime | None = Field(None, description="Source time of the newest batch stored")
