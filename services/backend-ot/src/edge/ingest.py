"""Check an edge collector's upload against the current poll plan, then store it through the one seam.

A reading is stored only if its point is in the plan now, on the device the batch names, and recorded.
Anything else is dropped and reported back, and the box doesn't resend it: the list it was read with is
gone. The fingerprint in the upload is only reported (it shows on the box's status); checking each point
is what keeps stale readings out.
"""

from datetime import datetime, timedelta

from pydantic import BaseModel

from acquisition.store_readings import store_readings
from schemas.acquisition import BatchReading, ReadingBatch
from schemas.edge import EdgePollPlan, EdgeReadingsResult, EdgeReadingsUpload

# A box's clock may run a little ahead; further ahead means a wrong clock, and a reading stored in the
# future would sit on every chart's live edge.
FUTURE_TOLERANCE = timedelta(minutes=5)


class SortedUpload(BaseModel):
    """An upload split into what may be stored and what is dropped."""

    batches: list[ReadingBatch]
    rejected_point_ids: list[int]
    rejected_batches: int


def sort_upload(site_id: int, plan: EdgePollPlan, upload: EdgeReadingsUpload, now: datetime) -> SortedUpload:
    """Keep the readings of points the plan still lists (pure: the caller passes the plan and the time)."""
    recorded_points_by_device = {
        device.device_id: {point.device_point_id for point in device.points if point.record_enabled}
        for device in plan.devices
    }
    device_names = {device.device_id: device.name for device in plan.devices}
    batches: list[ReadingBatch] = []
    rejected_point_ids: set[int] = set()
    rejected_batches = 0
    for batch in upload.batches:
        recorded_points = recorded_points_by_device.get(batch.device_id)
        if recorded_points is None or batch.timestamp > now + FUTURE_TOLERANCE:
            rejected_batches += 1
            continue
        values: dict[int, float | None] = {}  # one value per point: the last one sent wins
        for reading in batch.readings:
            if reading.device_point_id in recorded_points:
                values[reading.device_point_id] = reading.value
            else:
                rejected_point_ids.add(reading.device_point_id)
        if not values:
            continue
        batches.append(
            ReadingBatch(
                site_id=site_id,
                device_id=batch.device_id,
                device_name=device_names[batch.device_id],
                timestamp=batch.timestamp,
                readings=[
                    BatchReading(device_point_id=point_id, derived_value=value) for point_id, value in values.items()
                ],
            )
        )
    return SortedUpload(
        batches=batches, rejected_point_ids=sorted(rejected_point_ids), rejected_batches=rejected_batches
    )


async def store_upload(sorted_upload: SortedUpload, current_fingerprint: str) -> EdgeReadingsResult:
    """Store the kept batches, oldest first. Storing the same batch twice changes nothing (upsert)."""
    stored = 0
    latest: datetime | None = None
    for batch in sorted(sorted_upload.batches, key=lambda batch: batch.timestamp):
        result = await store_readings(batch)
        stored += result.successful
        latest = batch.timestamp if latest is None else max(latest, batch.timestamp)
    return EdgeReadingsResult(
        stored=stored,
        rejected_point_ids=sorted_upload.rejected_point_ids,
        rejected_batches=sorted_upload.rejected_batches,
        fingerprint=current_fingerprint,
        latest_timestamp=latest,
    )
