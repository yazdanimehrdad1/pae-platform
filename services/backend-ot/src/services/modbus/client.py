"""
Modbus TCP Client Module

Handles all Modbus TCP communication logic, connection management,
and error translation. Separated from the FastAPI application layer.

pymodbus' ModbusTcpClient is synchronous: every connect and read blocks its thread for the
whole network round trip. The async methods run those calls on a dedicated, bounded thread
pool (MODBUS_POLL_WORKERS), so a slow or dead device never stalls the event loop that serves
the API, and devices are really read in parallel.
"""

import asyncio
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import partial

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusException

from config import settings
from helpers.modbus import translate_modbus_error

__all__ = [
    "READABLE_REGISTER_KINDS",
    "ModbusClient",
    "get_modbus_executor",
    "require_readable_register_kind",
    "shutdown_modbus_executor",
]

# The register kinds a read supports (a point's poll_kind may also be "discretes": not read yet).
READABLE_REGISTER_KINDS = frozenset({"holding", "input", "coils"})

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


def require_readable_register_kind(kind: str) -> None:
    """Raise ValueError unless `kind` is a register kind a read supports (holding, input, coils)."""
    if kind not in READABLE_REGISTER_KINDS:
        raise ValueError(f"Invalid register kind: {kind}. Must be 'holding', 'input', or 'coils'")


@contextmanager
def modbus_client(
    host: str | None = None,
    port: int | None = None,
    timeout: float | None = None,
) -> Iterator[ModbusTcpClient]:
    """
    Context manager for Modbus TCP client connections.
    Ensures proper cleanup of sockets after use.

    Args:
        host: Modbus server hostname or IP (defaults to settings.modbus_host)
        port: Modbus server port (defaults to settings.modbus_port)
        timeout: Per-request timeout in seconds (defaults to settings.modbus_timeout_s)
    """
    client = ModbusTcpClient(
        host=host or settings.modbus_host,
        port=port or settings.modbus_port,
        timeout=timeout or settings.modbus_timeout_s,
        retries=settings.modbus_retries,
    )
    try:
        yield client
    finally:
        client.close()


class ModbusClient:
    """Wrapper class for Modbus TCP operations."""

    def read_registers(
        self,
        kind: str,
        address: int,
        count: int,
        server_id: int,
        host: str | None,
        port: int | None,
        timeout: float | None = None,
    ) -> list[int | bool]:
        """
        Read Modbus registers or coils (blocking).

        Args:
            kind: Type of register to read (holding, input, coils)
            address: Starting address
            count: Number of registers/bits to read
            server_id: Modbus unit/slave ID
            host: Modbus server hostname or IP address (None = the aggregator)
            port: Modbus server port (None = the aggregator's)
            timeout: Per-request timeout in seconds (None = settings.modbus_timeout_s)

        Returns:
            List of register values or bits

        Raises:
            ValueError: The register kind is not holding, input or coils (nothing is connected).
            Exception: Various Modbus exceptions that should be translated
        """
        require_readable_register_kind(kind)
        with modbus_client(host=host, port=port, timeout=timeout) as client:
            if not client.connect():
                raise ConnectionException("Failed to connect to Modbus server")

            if kind == "holding":
                result = client.read_holding_registers(address=address, count=count, device_id=server_id)
                if result.isError():
                    raise ModbusException(str(result))
                return result.registers

            elif kind == "input":
                result = client.read_input_registers(address=address, count=count, device_id=server_id)
                if result.isError():
                    raise ModbusException(str(result))
                return result.registers

            else:  # coils (require_readable_register_kind allows nothing else)
                result = client.read_coils(address=address, count=count, device_id=server_id)
                if result.isError():
                    raise ModbusException(str(result))
                return list[int | bool](result.bits)

    async def read_registers_async(
        self,
        kind: str,
        address: int,
        count: int,
        server_id: int,
        host: str | None,
        port: int | None,
        timeout: float | None = None,
    ) -> list[int | bool]:
        """read_registers on the Modbus thread pool, so the event loop keeps serving."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            get_modbus_executor(),
            partial(
                self.read_registers,
                kind=kind,
                address=address,
                count=count,
                server_id=server_id,
                host=host,
                port=port,
                timeout=timeout,
            ),
        )

    def modbus_server_health_check(self) -> tuple[bool, str]:
        """
        Perform a health check by connecting and reading a single holding register (blocking).

        Returns:
            Tuple of (success: bool, detail: str)
        """
        try:
            with modbus_client() as client:
                if not client.connect():
                    return False, "Failed to establish connection"

                result = client.read_holding_registers(
                    address=0,
                    count=1,
                    device_id=settings.modbus_device_id,
                )

                if result.isError():
                    return False, f"Read test failed: {result}"

                return True, "Connection and read test successful"

        except Exception as e:
            _, message = translate_modbus_error(e)
            return False, message

    async def modbus_server_health_check_async(self) -> tuple[bool, str]:
        """modbus_server_health_check on the Modbus thread pool."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(get_modbus_executor(), self.modbus_server_health_check)
