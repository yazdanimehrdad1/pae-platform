"""Limit how many Modbus sessions this process holds to one endpoint at once.

Some endpoints allow one session (a SEL RTAC refuses a second). Every connection the process opens
(the poller's lanes, the Modbus health check, the reachability probes) first takes a slot here:
at most MODBUS_SESSIONS_PER_ENDPOINT per host:port. The gate is per process, which is enough while
one process polls (the scheduler leader) and serves the probes of its deployment.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from config import settings
from schemas.internal_models import ModbusEndpoint

__all__ = ["EndpointGate", "endpoint_gate"]


class EndpointGate:
    """A semaphore per endpoint, created on first use."""

    def __init__(self, sessions_per_endpoint: int) -> None:
        self._sessions_per_endpoint = sessions_per_endpoint
        self._semaphores: dict[ModbusEndpoint, asyncio.Semaphore] = {}

    def _semaphore(self, endpoint: ModbusEndpoint) -> asyncio.Semaphore:
        semaphore = self._semaphores.get(endpoint)
        if semaphore is None:
            semaphore = asyncio.Semaphore(self._sessions_per_endpoint)
            self._semaphores[endpoint] = semaphore
        return semaphore

    @asynccontextmanager
    async def slot(
        self, endpoint: ModbusEndpoint, wait_s: float | None = None
    ) -> AsyncIterator[bool]:
        """Hold a session slot for the endpoint. Yields True once held; with `wait_s`, yields False
        if none is free within that many seconds (the caller must then not connect)."""
        semaphore = self._semaphore(endpoint)
        try:
            await asyncio.wait_for(semaphore.acquire(), timeout=wait_s)
        except TimeoutError:
            yield False
            return
        try:
            yield True
        finally:
            semaphore.release()


endpoint_gate = EndpointGate(settings.modbus_sessions_per_endpoint)
