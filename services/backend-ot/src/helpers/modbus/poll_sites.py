"""One poll cycle of every cloud-mode site: plan the endpoint lanes, read them, store the readings.

Lanes run in parallel (at most MODBUS_POLL_WORKERS at once, the Modbus thread pool's size), each
holding its endpoint's gate, so no endpoint ever gets more sessions than it allows. A lane stores
its devices' readings as soon as it is done. What is stored is unchanged by the lanes: a device's
failed ranges are stored as nulls, and a device with no value at all stores nothing.
"""

import asyncio
import time
from datetime import UTC, datetime
from functools import partial

from acquisition.store_readings import store_readings
from config import settings
from db.cloud_links import get_cloud_link
from helpers.modbus.lane_history import LaneHistory
from helpers.modbus.modbus_data_mapping import map_modbus_data_to_device_points
from helpers.modbus.poll_cycle import build_poll_cycle
from helpers.sites import get_complete_site_data_with_points
from logger import get_logger
from schemas.acquisition import BatchReading, ReadingBatch
from schemas.api_models import SiteResponse
from schemas.internal_models import (
    DeviceRead,
    DeviceReadResult,
    EndpointLane,
    LaneResult,
    ModbusEndpoint,
    SitePollInput,
)
from services.modbus.endpoint_gate import endpoint_gate
from services.modbus.session import get_modbus_executor, run_lane

logger = get_logger(__name__)

lane_history = LaneHistory(
    failures_before_backoff=settings.modbus_dead_endpoint_failures,
    backoff_cycles=settings.modbus_dead_endpoint_backoff_cycles,
)


async def _load_site(site: SiteResponse) -> SitePollInput | None:
    site_data = await get_complete_site_data_with_points(site.site_id)
    if site_data is None:
        return None
    return SitePollInput(
        site_id=site.site_id,
        site_name=site_data.name,
        devices=site_data.devices,
        cloud_link=await get_cloud_link(site.site_id),
    )


async def _store_device(device: DeviceRead, result: DeviceReadResult, timestamp: datetime) -> bool:
    """Decode and store one device's cycle. Returns whether anything was stored."""
    if result.failed_ranges:
        first = result.failed_ranges[0]
        logger.warning(
            "site_name='%s', device_name='%s': %d of %d read(s) failed, first %s@%s: [%s] %s",
            device.site_name,
            device.device_name,
            len(result.failed_ranges),
            len(device.chunks),
            first.poll_kind,
            first.start_index,
            first.status_code,
            first.error_message,
        )
    readings = map_modbus_data_to_device_points(
        timestamp_dt=timestamp,
        device_points_list=device.points,
        register_map=result.register_map,
        site_name=device.site_name,
        device_name=device.device_name,
    )
    if not readings:
        logger.warning(
            "site_name='%s', device_name='%s': no recorded points, nothing stored",
            device.site_name,
            device.device_name,
        )
        return False
    if all(reading.derived_value is None for reading in readings):
        logger.warning(
            "site_name='%s', device_name='%s': no value read, nothing stored",
            device.site_name,
            device.device_name,
        )
        return False
    stored = await store_readings(
        ReadingBatch(
            site_id=device.site_id,
            device_id=device.device_id,
            device_name=device.device_name,
            timestamp=timestamp,
            readings=[
                BatchReading(
                    device_point_id=reading.device_point_id, derived_value=reading.derived_value
                )
                for reading in readings
            ],
        )
    )
    return stored.successful > 0


async def _poll_lane(lane: EndpointLane, cycle_end: float, timestamp: datetime) -> None:
    """Read one lane while holding its endpoint's gate, then store what it read."""
    started = time.monotonic()
    async with endpoint_gate.slot(lane.endpoint):
        loop = asyncio.get_running_loop()
        result: LaneResult = await loop.run_in_executor(
            get_modbus_executor(), partial(run_lane, lane, cycle_end)
        )
    lane_history.record(result)
    if not result.connected:
        logger.warning(
            "Modbus endpoint %s: failed to connect, %d device(s) not read",
            lane.endpoint.label,
            len(lane.devices),
        )
        return

    stored_devices = 0
    for device, device_result in zip(lane.devices, result.devices, strict=True):
        if await _store_device(device, device_result, timestamp):
            stored_devices += 1
    logger.info(
        "Modbus endpoint %s: %d/%d device(s) stored, %d read(s) in %.2fs",
        lane.endpoint.label,
        stored_devices,
        len(lane.devices),
        sum(len(device.chunks) for device in lane.devices),
        time.monotonic() - started,
    )


async def poll_cloud_sites(sites: list[SiteResponse]) -> None:
    """Poll every device of these (cloud-mode) sites once, one lane per endpoint."""
    cycle_start = time.monotonic()
    cycle_end = (
        cycle_start + settings.poll_interval_seconds - settings.modbus_lane_deadline_margin_s
    )
    timestamp = datetime.now(UTC)

    site_inputs = [
        site_input for site in sites if (site_input := await _load_site(site)) is not None
    ]
    lanes = build_poll_cycle(
        site_inputs,
        aggregator=ModbusEndpoint(host=settings.modbus_host, port=settings.modbus_port),
        default_timeout_s=settings.modbus_timeout_s,
        read_last=lane_history.read_last,
    )
    lanes_this_cycle = [lane for lane in lanes if lane_history.take_turn(lane.endpoint)]
    outcomes = await asyncio.gather(
        *[_poll_lane(lane, cycle_end, timestamp) for lane in lanes_this_cycle],
        return_exceptions=True,
    )
    for lane, outcome in zip(lanes_this_cycle, outcomes, strict=True):
        if isinstance(outcome, BaseException):
            logger.error(
                "Modbus endpoint %s: poll failed: %s",
                lane.endpoint.label,
                outcome,
                exc_info=outcome,
            )
    logger.info(
        "Modbus poll cycle: %d site(s), %d endpoint(s) read, %d backed off, %.2fs",
        len(site_inputs),
        len(lanes_this_cycle),
        len(lanes) - len(lanes_this_cycle),
        time.monotonic() - cycle_start,
    )
