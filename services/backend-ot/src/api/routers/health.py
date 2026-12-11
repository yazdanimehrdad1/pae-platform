"""Health check endpoints."""

import asyncio
import time
from typing import Any

from fastapi import APIRouter, HTTPException, Response, status
from pymodbus.client import ModbusTcpClient

from api.controllers.devices import get_all_devices, get_device_by_id
from cache.connection import check_redis_health
from config import settings
from db.cloud_links import get_cloud_link
from db.connection import check_db_health
from db.sites import get_site_by_id
from scheduler.engine import scheduler_ready
from schemas.api_models import (
    DeviceHealthStatus,
    DeviceListItem,
    HealthResponse,
    LivenessResponse,
    ReachabilityProbe,
    SiteDevicesHealthResponse,
)
from services.modbus.client import ModbusClient

router = APIRouter()

modbus_client = ModbusClient()


@router.get("/healthz", response_model=LivenessResponse)
async def health_check() -> LivenessResponse:
    """
    Liveness: the API process is up. No I/O, and no configuration in the body: nginx serves
    this without a login (Docker and deploy health checks use it).
    """
    return LivenessResponse(ok=True, detail="API is healthy")


@router.get("/readyz")
async def readiness_check(response: Response) -> dict[str, Any]:
    """
    Readiness probe for Kubernetes.

    Gates on the hard runtime dependencies — Postgres and Redis — using the
    lightweight shared health checks (a `SELECT 1` and a Redis PING). Returns
    HTTP 503 if either is unreachable so k8s stops routing traffic to the pod.
    Kept intentionally cheap: it runs on every probe interval.

    Also 503 while the scheduler isn't running (still waiting for Redis, or it failed to
    start): polling, alarms and reports would silently be off. SCHEDULER_ENABLED=false counts
    as ready.
    """
    db_ok = await check_db_health()
    redis_ok = await check_redis_health()
    scheduler_ok = scheduler_ready()

    ready = db_ok and redis_ok and scheduler_ok
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "ready": ready,
        "checks": {"database": db_ok, "redis": redis_ok, "scheduler": scheduler_ok},
    }


@router.get("/health_modbus_client", response_model=HealthResponse)
async def health_modbus_client():
    """Connects to the Modbus server and reads a single register to confirm end-to-end communication."""
    ok, detail = await modbus_client.modbus_server_health_check_async()
    return HealthResponse(
        ok=ok,
        host=settings.modbus_host,
        port=settings.modbus_port,
        device_id=settings.modbus_device_id,
        detail=detail
    )

async def _probe(host: str, port: int, timeout: float) -> ReachabilityProbe:
    """Open (and close) one Modbus TCP connection to host:port and time it."""
    def _connect() -> bool:
        client = ModbusTcpClient(host=host, port=port, timeout=timeout)
        try:
            connected: bool = client.connect()  # pymodbus leaves connect() untyped
            return connected
        finally:
            client.close()

    t0 = time.monotonic()
    try:
        connected = await asyncio.to_thread(_connect)
    except Exception as exc:
        return ReachabilityProbe(host=host, port=port, reachable=False, error=str(exc))
    latency_ms = round((time.monotonic() - t0) * 1000, 2)
    return ReachabilityProbe(
        host=host,
        port=port,
        reachable=connected,
        latency_ms=latency_ms if connected else None,
        error=None if connected else "TCP connection refused or timed out",
    )


async def _check_device_reachability(
    device: DeviceListItem, aggregator_host: str, aggregator_port: int
) -> DeviceHealthStatus:
    timeout = device.timeout or settings.modbus_timeout_s
    aggregator, direct = await asyncio.gather(
        _probe(aggregator_host, aggregator_port, timeout),
        _probe(device.host, device.port, timeout),
    )
    used = aggregator if device.read_from_aggregator else direct
    return DeviceHealthStatus(
        device_id=device.device_id,
        name=device.name,
        read_from_aggregator=device.read_from_aggregator,
        poll_enabled=device.poll_enabled,
        host=used.host,
        port=used.port,
        reachable=used.reachable,
        latency_ms=used.latency_ms,
        error=used.error,
        aggregator=aggregator,
        device=direct,
    )


_EDGE_SITE_NOT_PROBED: dict[int | str, dict[str, Any]] = {
    409: {"description": "The site is in edge mode: its devices are read on site, not from the cloud"}
}


async def _cloud_poll_aggregator(site_id: int) -> tuple[str, int]:
    """The aggregator address the cloud poller reads this site at: its cloud link, else the global one.

    These probes test the cloud poller's path, so an edge site (its devices are read on site) is 409.
    """
    site = await get_site_by_id(site_id)
    if site is not None and site.acquisition_mode == "edge":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Site {site_id} gets its readings from an edge collector on site; "
            "the cloud does not probe its devices",
        )
    link = await get_cloud_link(site_id)
    if link is not None:
        return link.aggregator_host, link.aggregator_port
    return settings.modbus_host, settings.modbus_port


@router.get(
    "/healthz/site/{site_id}", response_model=SiteDevicesHealthResponse, responses=_EDGE_SITE_NOT_PROBED
)
async def site_devices_health(site_id: int):
    """
    Check Modbus TCP reachability for every active device in a cloud-mode site.

    Each device gets two probes, the aggregator host/port and its own host/port. The
    top-level result (and the reachable count) is the path the poller uses: the aggregator
    for read_from_aggregator=true, else the device. All devices are checked concurrently.
    An edge-mode site is 409: its devices are read on site, not from the cloud.
    """
    aggregator_host, aggregator_port = await _cloud_poll_aggregator(site_id)
    try:
        devices = await get_all_devices(site_id)
    except Exception:
        devices = []

    results: list[DeviceHealthStatus] = await asyncio.gather(
        *[_check_device_reachability(d, aggregator_host, aggregator_port) for d in devices]
    )

    reachable_count = sum(1 for r in results if r.reachable)
    return SiteDevicesHealthResponse(
        site_id=site_id,
        total=len(results),
        reachable=reachable_count,
        unreachable=len(results) - reachable_count,
        devices=list(results),
    )


@router.get(
    "/healthz/site/{site_id}/device/{device_id}",
    response_model=DeviceHealthStatus,
    responses=_EDGE_SITE_NOT_PROBED,
)
async def device_health(site_id: int, device_id: int):
    """Check Modbus TCP reachability for a single device, via the aggregator and directly.

    An edge-mode site is 409: its devices are read on site, not from the cloud."""
    aggregator_host, aggregator_port = await _cloud_poll_aggregator(site_id)
    try:
        device = await get_device_by_id(site_id, device_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found in site {site_id}") from None
    return await _check_device_reachability(device, aggregator_host, aggregator_port)
