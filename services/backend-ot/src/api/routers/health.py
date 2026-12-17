"""Health check endpoints."""

import asyncio
import time
from collections.abc import Sequence
from functools import partial
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status

from api.auth import authorize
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
from schemas.internal_models import ModbusEndpoint
from services.modbus.endpoint_gate import endpoint_gate
from services.modbus.session import can_connect, get_modbus_executor, read_one_register

# Open: container liveness/readiness (Docker and deploy health checks, no login).
router = APIRouter()
# Login needed: these open Modbus sessions.
probe_router = APIRouter(dependencies=[Depends(authorize())])


def _busy_detail(endpoint: ModbusEndpoint) -> str:
    return (
        f"Busy: {endpoint.label} allows {settings.modbus_sessions_per_endpoint} session(s) and the "
        "poller is using them; try again"
    )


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


@probe_router.get("/health_modbus_client", response_model=HealthResponse)
async def health_modbus_client():
    """Connects to the global aggregator and reads one register to confirm end-to-end communication.

    It waits up to MODBUS_TIMEOUT_S for a session slot (the poller may hold the only one), then
    reports busy instead of opening a second session."""
    endpoint = ModbusEndpoint(host=settings.modbus_host, port=settings.modbus_port)
    async with endpoint_gate.slot(endpoint, wait_s=settings.modbus_timeout_s) as acquired:
        if acquired:
            ok, detail = await asyncio.get_running_loop().run_in_executor(
                get_modbus_executor(),
                partial(read_one_register, endpoint, settings.modbus_device_id, settings.modbus_timeout_s),
            )
        else:
            ok, detail = False, _busy_detail(endpoint)
    return HealthResponse(
        ok=ok,
        host=settings.modbus_host,
        port=settings.modbus_port,
        device_id=settings.modbus_device_id,
        detail=detail
    )

async def _probe(endpoint: ModbusEndpoint, timeout: float) -> ReachabilityProbe:
    """Open (and close) one Modbus TCP connection to the endpoint and time it.

    It holds the endpoint's session slot, waiting up to `timeout` for it (the poller may hold the
    only one); if none frees up, the endpoint is reported busy, not probed."""
    host, port = endpoint.host, endpoint.port
    async with endpoint_gate.slot(endpoint, wait_s=timeout) as acquired:
        if not acquired:
            return ReachabilityProbe(host=host, port=port, reachable=False, error=_busy_detail(endpoint))
        started = time.monotonic()
        try:
            connected = await asyncio.to_thread(can_connect, endpoint, timeout)
        except Exception as exc:
            return ReachabilityProbe(host=host, port=port, reachable=False, error=str(exc))
    latency_ms = round((time.monotonic() - started) * 1000, 2)
    return ReachabilityProbe(
        host=host,
        port=port,
        reachable=connected,
        latency_ms=latency_ms if connected else None,
        error=None if connected else "TCP connection refused or timed out",
    )


def _probe_timeout(device: DeviceListItem) -> float:
    return device.timeout or settings.modbus_timeout_s


def _device_endpoints(device: DeviceListItem, aggregator: ModbusEndpoint) -> tuple[ModbusEndpoint, ModbusEndpoint]:
    return aggregator, ModbusEndpoint(host=device.host, port=device.port)


async def _probe_endpoints(
    devices: Sequence[DeviceListItem], aggregator: ModbusEndpoint
) -> dict[ModbusEndpoint, ReachabilityProbe]:
    """Probe each distinct endpoint of these devices once, concurrently (each through its gate),
    with the longest timeout any of its devices asks for."""
    timeouts: dict[ModbusEndpoint, float] = {}
    for device in devices:
        for endpoint in _device_endpoints(device, aggregator):
            timeouts[endpoint] = max(timeouts.get(endpoint, 0.0), _probe_timeout(device))
    probes = await asyncio.gather(*[_probe(endpoint, timeout) for endpoint, timeout in timeouts.items()])
    return dict(zip(timeouts, probes, strict=True))


def _device_health(
    device: DeviceListItem, aggregator: ModbusEndpoint, probes: dict[ModbusEndpoint, ReachabilityProbe]
) -> DeviceHealthStatus:
    aggregator_endpoint, direct_endpoint = _device_endpoints(device, aggregator)
    aggregator_probe, direct = probes[aggregator_endpoint], probes[direct_endpoint]
    used = aggregator_probe if device.read_from_aggregator else direct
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
        aggregator=aggregator_probe,
        device=direct,
    )


_EDGE_SITE_NOT_PROBED: dict[int | str, dict[str, Any]] = {
    409: {"description": "The site is in edge mode: its devices are read on site, not from the cloud"}
}


async def _cloud_poll_aggregator(site_id: int) -> ModbusEndpoint:
    """The aggregator address the cloud poller reads this site at: its cloud link, else the global one.

    These probes test the cloud poller's path, so an edge site (its devices are read on site) is 409.
    """
    site = await get_site_by_id(site_id)
    if site is not None and site.acquisition_mode == "edge":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Site {site_id} gets its readings from an edge mux on site; "
            "the cloud does not probe its devices",
        )
    link = await get_cloud_link(site_id)
    if link is not None:
        return ModbusEndpoint(host=link.aggregator_host, port=link.aggregator_port)
    return ModbusEndpoint(host=settings.modbus_host, port=settings.modbus_port)


@probe_router.get(
    "/healthz/site/{site_id}", response_model=SiteDevicesHealthResponse, responses=_EDGE_SITE_NOT_PROBED
)
async def site_devices_health(site_id: int):
    """
    Check Modbus TCP reachability for every active device in a cloud-mode site.

    Each device gets two probes, the aggregator host/port and its own host/port. The
    top-level result (and the reachable count) is the path the poller uses: the aggregator
    for read_from_aggregator=true, else the device. Each distinct endpoint is probed once, all
    concurrently, each through its session gate (busy if the poller holds it past the timeout).
    An edge-mode site is 409: its devices are read on site, not from the cloud.
    """
    aggregator = await _cloud_poll_aggregator(site_id)
    try:
        devices = await get_all_devices(site_id)
    except Exception:
        devices = []

    probes = await _probe_endpoints(devices, aggregator)
    results = [_device_health(device, aggregator, probes) for device in devices]

    reachable_count = sum(1 for r in results if r.reachable)
    return SiteDevicesHealthResponse(
        site_id=site_id,
        total=len(results),
        reachable=reachable_count,
        unreachable=len(results) - reachable_count,
        devices=list(results),
    )


@probe_router.get(
    "/healthz/site/{site_id}/device/{device_id}",
    response_model=DeviceHealthStatus,
    responses=_EDGE_SITE_NOT_PROBED,
)
async def device_health(site_id: int, device_id: int):
    """Check Modbus TCP reachability for a single device, via the aggregator and directly.

    An edge-mode site is 409: its devices are read on site, not from the cloud."""
    aggregator = await _cloud_poll_aggregator(site_id)
    try:
        device = await get_device_by_id(site_id, device_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found in site {site_id}") from None
    return _device_health(device, aggregator, await _probe_endpoints([device], aggregator))
