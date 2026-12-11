"""store_readings: the single entry point for readings into device_points_readings."""

from helpers.modbus.store_data_readings import DbStoreResult, store_device_data_in_db
from schemas.acquisition import ReadingBatch
from schemas.db_models.orm_models import DevicePointsReading


async def store_readings(batch: ReadingBatch) -> DbStoreResult:
    """Store one device's readings taken at batch.timestamp.

    The caller has already checked that the device and its points belong to the site. Rows are
    upserted on (timestamp, point), so a batch stored again (a retry or a backfill) changes nothing.
    """
    rows = [
        DevicePointsReading(
            timestamp=batch.timestamp,
            site_id=batch.site_id,
            device_id=batch.device_id,
            device_point_id=reading.device_point_id,
            derived_value=reading.derived_value,
        )
        for reading in batch.readings
    ]
    return await store_device_data_in_db(
        batch.device_id, batch.site_id, rows, batch.timestamp, device_name=batch.device_name
    )
