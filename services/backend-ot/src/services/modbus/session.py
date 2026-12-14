"""
Modbus TCP sessions: one connection per endpoint lane, kept for the lane's whole cycle.

pymodbus' ModbusTcpClient is synchronous: every connect and read blocks its thread for the whole
network round trip. A lane runs in ONE call on a dedicated, bounded thread pool
(MODBUS_POLL_WORKERS threads), so its client stays on one thread, a slow or dead device never
stalls the event loop that serves the API, and different endpoints are read in parallel.

Callers hold the endpoint's gate (services.modbus.endpoint_gate) around anything here, so the
process never opens more sessions to one endpoint than it allows.
"""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusException

from config import settings
from constants.modbus import MODBUS_POLL_DEADLINE_MISSED_MESSAGE, MODBUS_POLL_DEADLINE_MISSED_STATUS
from helpers.modbus import translate_modbus_error
from schemas.internal_models import (
    DeviceRead,
    DeviceReadResult,
    EndpointLane,
    FailedScanRange,
    LaneResult,
    ModbusEndpoint,
    PollKind,
    RegisterChunk,
    RegisterMap,
)

__all__ = [
    "LaneSession",
    "ModbusSession",
    "can_connect",
    "get_modbus_executor",
    "read_one_register",
    "run_lane",
    "shutdown_modbus_executor",
]

_modbus_executor: ThreadPoolExecutor | None = None


def get_modbus_executor() -> ThreadPoolExecutor:
    """Return the thread pool for blocking Modbus calls, creating it on first use."""
    global _modbus_executor
    if _modbus_executor is None:
        _modbus_executor = ThreadPoolExecutor(
            max_workers=settings.modbus_poll_workers,
            thread_name_prefix="modbus-poll",
        )
    return _modbus_executor


def shutdown_modbus_executor() -> None:
    """Shut the Modbus thread pool down (app shutdown); the next call creates a fresh one."""
    global _modbus_executor
    if _modbus_executor is not None:
        _modbus_executor.shutdown(wait=False, cancel_futures=True)
        _modbus_executor = None


class LaneSession(Protocol):
    """One connection to one endpoint (ModbusSession; tests pass a fake)."""

    @property
    def connected(self) -> bool: ...

    def connect(self) -> bool: ...

    def read(self, kind: PollKind, address: int, count: int, unit_id: int) -> list[int | bool]: ...

    def close(self) -> None: ...


class ModbusSession:
    """A pymodbus TCP client for one endpoint. No retries: the next poll cycle is the retry."""

    def __init__(self, endpoint: ModbusEndpoint, timeout_s: float) -> None:
        self._client = ModbusTcpClient(
            host=endpoint.host, port=endpoint.port, timeout=timeout_s, retries=0
        )

    @property
    def connected(self) -> bool:
        return bool(self._client.connected)

    def connect(self) -> bool:
        return bool(self._client.connect())

    def read(self, kind: PollKind, address: int, count: int, unit_id: int) -> list[int | bool]:
        """Read `count` registers (or coils) from `address` of unit `unit_id`.

        Raises:
            ConnectionException: The connection is gone and could not be opened again.
            ModbusException: The device answered with an error, or did not answer in time.
        """
        if kind == "holding":
            response = self._client.read_holding_registers(
                address=address, count=count, device_id=unit_id
            )
        elif kind == "input":
            response = self._client.read_input_registers(
                address=address, count=count, device_id=unit_id
            )
        else:
            response = self._client.read_coils(address=address, count=count, device_id=unit_id)
        if response.isError():
            raise ModbusException(str(response))
        if kind == "coils":
            # Coils come back padded to whole bytes: keep only the ones asked for.
            return list[int | bool](response.bits[:count])
        return list[int | bool](response.registers)

    def close(self) -> None:
        self._client.close()


OpenSession = Callable[[ModbusEndpoint, float], LaneSession]


def _failed(chunk: RegisterChunk, status_code: int, error_message: str) -> FailedScanRange:
    return FailedScanRange(
        poll_kind=chunk.poll_kind,
        start_index=chunk.start_index,
        count=chunk.count,
        status_code=status_code,
        error_message=error_message,
    )


def _all_failed(device: DeviceRead, status_code: int, error_message: str) -> DeviceReadResult:
    return DeviceReadResult(
        device_id=device.device_id,
        failed_ranges=[_failed(chunk, status_code, error_message) for chunk in device.chunks],
    )


def run_lane(
    lane: EndpointLane,
    cycle_end: float,
    open_session: OpenSession = ModbusSession,
    clock: Callable[[], float] = time.monotonic,
) -> LaneResult:
    """Read every chunk of the lane over one session, in order (blocking: run it on the pool).

    - The session doesn't connect: every device fails, and nothing more is tried.
    - A read fails (an error or no answer in time): only that chunk fails, and the lane goes on.
    - The connection is lost: it is opened again once; if that fails, the rest of the lane fails.
    - A read starts only if it can time out by `cycle_end` (on `clock`); the rest of the lane fails.
    """
    endpoint = lane.endpoint
    session = open_session(endpoint, lane.timeout_s)
    try:
        if not session.connect():
            status_code, message = translate_modbus_error(
                ConnectionException("connect failed"), host=endpoint.host, port=endpoint.port
            )
            return LaneResult(
                endpoint=endpoint,
                connected=False,
                devices=[_all_failed(device, status_code, message) for device in lane.devices],
            )

        connection_lost: tuple[int, str] | None = None
        results: list[DeviceReadResult] = []
        for device in lane.devices:
            result = DeviceReadResult(device_id=device.device_id)
            values: dict[int, int | bool] = {}
            for chunk in device.chunks:
                if connection_lost is None and not session.connected and not session.connect():
                    connection_lost = translate_modbus_error(
                        ConnectionException("reconnect failed"),
                        host=endpoint.host,
                        port=endpoint.port,
                    )
                if connection_lost is not None:
                    result.failed_ranges.append(_failed(chunk, *connection_lost))
                    continue
                if clock() + lane.timeout_s > cycle_end:
                    result.failed_ranges.append(
                        _failed(
                            chunk,
                            MODBUS_POLL_DEADLINE_MISSED_STATUS,
                            MODBUS_POLL_DEADLINE_MISSED_MESSAGE,
                        )
                    )
                    continue
                try:
                    registers = session.read(
                        chunk.poll_kind, chunk.request_address, chunk.count, device.unit_id
                    )
                except Exception as error:
                    result.had_read_error = True
                    status_code, message = translate_modbus_error(
                        error, host=endpoint.host, port=endpoint.port, timeout=lane.timeout_s
                    )
                    result.failed_ranges.append(_failed(chunk, status_code, message))
                    continue
                # Keyed by the address the points name (start_index), not the one on the wire.
                values.update(
                    {chunk.start_index + offset: value for offset, value in enumerate(registers)}
                )
            result.register_map = RegisterMap(values=values)
            results.append(result)
        return LaneResult(endpoint=endpoint, connected=True, devices=results)
    finally:
        session.close()


def can_connect(endpoint: ModbusEndpoint, timeout_s: float) -> bool:
    """Open (and close) one connection to the endpoint (blocking)."""
    session = ModbusSession(endpoint, timeout_s)
    try:
        return session.connect()
    finally:
        session.close()


def read_one_register(endpoint: ModbusEndpoint, unit_id: int, timeout_s: float) -> tuple[bool, str]:
    """Connect and read holding register 0 of `unit_id` (blocking): (ok, detail)."""
    session = ModbusSession(endpoint, timeout_s)
    try:
        if not session.connect():
            return False, "Failed to establish connection"
        session.read("holding", address=0, count=1, unit_id=unit_id)
        return True, "Connection and read test successful"
    except Exception as error:
        _, message = translate_modbus_error(
            error, host=endpoint.host, port=endpoint.port, timeout=timeout_s
        )
        return False, message
    finally:
        session.close()
