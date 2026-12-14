"""Plan one poll cycle: every cloud-mode site's reads, grouped into one lane per endpoint (pure, no I/O).

A lane is read over a single connection, so an endpoint that allows one session (a SEL RTAC) is
never asked for two. Devices of several sites that share an endpoint share its lane.
"""

from constants.modbus import MODBUS_MAX_REGISTERS_PER_READ
from schemas.api_models import DeviceScanRanges, DeviceWithPoints
from schemas.internal_models import (
    DeviceRead,
    EndpointLane,
    ModbusEndpoint,
    PollKind,
    RegisterChunk,
    SitePollInput,
)

_KINDS: tuple[PollKind, ...] = ("holding", "input", "coils")


def scan_range_chunks(
    scan_ranges: DeviceScanRanges, modbus_address_mode: str
) -> list[RegisterChunk]:
    """A device's scan ranges as read requests: split to MODBUS_MAX_REGISTERS_PER_READ, and shifted
    down by one on the wire when the device numbers its registers from 1."""
    address_offset = -1 if modbus_address_mode == "one_based" else 0
    chunks: list[RegisterChunk] = []
    for poll_kind in _KINDS:
        for scan_range in getattr(scan_ranges, poll_kind):
            chunk_start = scan_range.start_index
            range_end = scan_range.start_index + scan_range.count
            while chunk_start < range_end:
                chunk_count = min(MODBUS_MAX_REGISTERS_PER_READ, range_end - chunk_start)
                chunks.append(
                    RegisterChunk(
                        poll_kind=poll_kind,
                        start_index=chunk_start,
                        count=chunk_count,
                        request_address=chunk_start + address_offset,
                    )
                )
                chunk_start += chunk_count
    return chunks


def _device_endpoint(
    device: DeviceWithPoints, site: SitePollInput, aggregator: ModbusEndpoint
) -> ModbusEndpoint:
    """Where the device is read: an aggregator device at its site's cloud link (else the global
    aggregator), any other device at its own host and port."""
    if not device.read_from_aggregator:
        return ModbusEndpoint(host=device.host, port=device.port)
    if site.cloud_link is not None:
        return ModbusEndpoint(
            host=site.cloud_link.aggregator_host, port=site.cloud_link.aggregator_port
        )
    return aggregator


def build_poll_cycle(
    sites: list[SitePollInput],
    aggregator: ModbusEndpoint,
    default_timeout_s: float,
    read_last: frozenset[int] = frozenset(),
) -> list[EndpointLane]:
    """The cycle's lanes, one per endpoint.

    Read: poll-enabled devices that aren't deleted, have scan ranges and at least one NATIVE point.
    A lane's timeout is MODBUS_TIMEOUT_S (default_timeout_s) for an aggregator; at a device's own
    endpoint, the longest of its devices' own timeouts, falling back to the default. Devices are in
    (site, device) order, except those in `read_last` (a read failed last cycle and may have used a
    whole timeout): they go at the end, so a dead device can't push the healthy ones past the deadline.
    """
    devices_by_endpoint: dict[ModbusEndpoint, list[DeviceRead]] = {}
    timeouts_by_endpoint: dict[ModbusEndpoint, float] = {}
    for site in sorted(sites, key=lambda site: site.site_id):
        for device in sorted(site.devices, key=lambda device: device.device_id):
            if (
                not device.poll_enabled
                or device.deleted_at is not None
                or device.scan_ranges is None
            ):
                continue
            points = [point for point in device.points.native if point.deleted_at is None]
            chunks = scan_range_chunks(device.scan_ranges, device.modbus_address_mode)
            if not points or not chunks:
                continue
            endpoint = _device_endpoint(device, site, aggregator)
            device_timeout_s = (
                default_timeout_s
                if device.read_from_aggregator
                else (device.timeout or default_timeout_s)
            )
            timeouts_by_endpoint[endpoint] = max(
                timeouts_by_endpoint.get(endpoint, 0.0), device_timeout_s
            )
            devices_by_endpoint.setdefault(endpoint, []).append(
                DeviceRead(
                    site_id=site.site_id,
                    site_name=site.site_name,
                    device_id=device.device_id,
                    device_name=device.name,
                    unit_id=device.server_address,
                    chunks=chunks,
                    points=points,
                )
            )

    return [
        EndpointLane(
            endpoint=endpoint,
            timeout_s=timeouts_by_endpoint[endpoint],
            devices=sorted(devices, key=lambda device: device.device_id in read_last),
        )
        for endpoint, devices in devices_by_endpoint.items()
    ]
