"""The readings every acquisition path hands to acquisition.store_readings.

The cloud poller builds one today; edge ingest will build one from what an edge collector pushes.
Nothing past store_readings sees which path a batch came from.
"""

from pydantic import AwareDatetime, BaseModel, Field


class BatchReading(BaseModel):
    """One point's value in a batch."""

    device_point_id: int = Field(..., ge=1, description="The device point read")
    derived_value: float | None = Field(..., description="The decoded value; null when the point could not be read")


class ReadingBatch(BaseModel):
    """The readings of one device at one moment."""

    site_id: int = Field(..., ge=1)
    device_id: int = Field(..., ge=1)
    device_name: str = Field("", description="For logs only")
    timestamp: AwareDatetime = Field(..., description="When the device was read, at the source (UTC)")
    readings: list[BatchReading] = Field(default_factory=list)
