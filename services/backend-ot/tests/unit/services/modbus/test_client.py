"""Unit tests for the Modbus client's thread pool and timeouts (services.modbus.client).

Invariants guarded: blocking Modbus calls get their own pool, sized by MODBUS_POLL_WORKERS (so
dead devices can't exhaust the default pool the live stream uses); shutting it down lets the
next call start a fresh one; a request's timeout is the one given, or MODBUS_TIMEOUT_S when none;
a read of a kind other than holding, input or coils is refused before any connection.
"""

from collections.abc import Iterator

import pytest

import services.modbus.client as client_module
from config import settings
from services.modbus.client import (
    ModbusClient,
    get_modbus_executor,
    modbus_client,
    require_readable_register_kind,
    shutdown_modbus_executor,
)


@pytest.fixture(autouse=True)
def fresh_modbus_executor() -> Iterator[None]:
    shutdown_modbus_executor()
    yield
    shutdown_modbus_executor()


class FakeModbusTcpClient:
    """Stands in for pymodbus' client: records what it was built with, opens no socket."""

    built_with: list[tuple[str, int, float, int]] = []

    def __init__(self, host: str, port: int, timeout: float, retries: int) -> None:
        FakeModbusTcpClient.built_with.append((host, port, timeout, retries))

    def close(self) -> None:
        pass


@pytest.fixture
def fake_tcp_client(monkeypatch: pytest.MonkeyPatch) -> type[FakeModbusTcpClient]:
    FakeModbusTcpClient.built_with = []
    monkeypatch.setattr(client_module, "ModbusTcpClient", FakeModbusTcpClient)
    return FakeModbusTcpClient


class TestModbusThreadPool:
    def test_the_pool_is_sized_by_the_setting(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "modbus_poll_workers", 3)

        executor = get_modbus_executor()

        assert executor._max_workers == 3

    def test_the_pool_is_created_once_and_reused(self):
        assert get_modbus_executor() is get_modbus_executor()

    def test_after_shutdown_the_next_call_creates_a_fresh_pool(self):
        first = get_modbus_executor()

        shutdown_modbus_executor()

        assert get_modbus_executor() is not first

    def test_shutdown_without_a_pool_is_harmless(self):
        shutdown_modbus_executor()
        shutdown_modbus_executor()


class TestRequestTimeout:
    def test_the_given_timeout_is_used(self, fake_tcp_client: type[FakeModbusTcpClient]):
        with modbus_client(host="10.0.0.10", port=1502, timeout=1.5):
            pass

        assert fake_tcp_client.built_with == [("10.0.0.10", 1502, 1.5, settings.modbus_retries)]

    def test_without_a_timeout_the_setting_is_used(
        self, fake_tcp_client: type[FakeModbusTcpClient]
    ):
        with modbus_client(host="10.0.0.10", port=1502):
            pass

        assert fake_tcp_client.built_with[0][2] == settings.modbus_timeout_s

    def test_without_a_host_the_aggregator_is_used(
        self, fake_tcp_client: type[FakeModbusTcpClient]
    ):
        with modbus_client():
            pass

        host, port, _, _ = fake_tcp_client.built_with[0]
        assert (host, port) == (settings.modbus_host, settings.modbus_port)


class TestRegisterKind:
    @pytest.mark.parametrize("kind", ["holding", "input", "coils"])
    def test_readable_kinds_pass(self, kind: str):
        require_readable_register_kind(kind)

    @pytest.mark.parametrize("kind", ["discretes", "HOLDING", ""])
    def test_other_kinds_are_refused(self, kind: str):
        with pytest.raises(ValueError, match="Invalid register kind"):
            require_readable_register_kind(kind)

    def test_a_read_of_another_kind_opens_no_connection(
        self, fake_tcp_client: type[FakeModbusTcpClient]
    ):
        with pytest.raises(ValueError, match="Invalid register kind"):
            ModbusClient().read_registers(
                kind="discretes", address=0, count=1, server_id=1, host="10.0.0.10", port=1502
            )

        assert fake_tcp_client.built_with == []
