"""Build an edge collector's poll plan from the site's devices and points (pure, no I/O)."""

from schemas.api_models import DevicePointResponse, DeviceWithPoints
from schemas.edge import EdgePollDevice, EdgePollPlan, EdgePollPoint


def _plan_point(point: DevicePointResponse) -> EdgePollPoint:
    return EdgePollPoint(
        device_point_id=point.id,
        name=point.name,
        address=point.address,
        size=point.size,
        data_type=point.data_type,
        byte_order=point.byte_order,
        word_order=point.word_order,
        scale_factor=point.scale_factor,
        record_enabled=point.record_enabled,
    )


def build_poll_plan(
    site_id: int,
    fingerprint: str,
    devices: list[DeviceWithPoints],
    aggregator_host: str | None,
    aggregator_port: int,
) -> EdgePollPlan:
    """The devices the box reads and how.

    Kept: poll-enabled devices that aren't deleted, have scan ranges and at least one NATIVE point
    (the same devices the cloud poller would read). A device that reads from the aggregator is read
    at the pairing's aggregator address; without one, at its own host and port.
    """
    plan_devices: list[EdgePollDevice] = []
    for device in devices:
        if not device.poll_enabled or device.deleted_at is not None or device.scan_ranges is None:
            continue
        points = [_plan_point(point) for point in device.points.native if point.deleted_at is None]
        if not points:
            continue
        reads_aggregator = device.read_from_aggregator and aggregator_host is not None
        plan_devices.append(
            EdgePollDevice(
                device_id=device.device_id,
                name=device.name,
                host=aggregator_host if reads_aggregator and aggregator_host is not None else device.host,
                port=aggregator_port if reads_aggregator else device.port,
                server_address=device.server_address,
                timeout=None if reads_aggregator else device.timeout,
                modbus_address_mode=device.modbus_address_mode,
                scan_ranges=device.scan_ranges,
                points=sorted(points, key=lambda point: point.address),
            )
        )
    return EdgePollPlan(site_id=site_id, fingerprint=fingerprint, devices=plan_devices)
