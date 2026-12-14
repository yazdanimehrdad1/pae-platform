"""
Unit tests for the device reachability probe behind /healthz/site/{site_id}[/device/{device_id}].

Guards that every device gets two probes (the aggregator and its own host/port), that the
top-level result is the probe of the path the poller reads through (read_from_aggregator picks
it), that a failed connect is reported with its error and no latency, that each distinct
endpoint is connected to once however many devices share it, and that a probe never opens a
second session to an endpoint whose only one is held (the poller's lane): it reports busy.
"""

from datetime import UTC, datetime

import pytest

import api.routers.health as health
from config import settings
from schemas.api_models import DeviceListItem
from schemas.internal_models import ModbusEndpoint
from services.modbus.endpoint_gate import EndpointGate

DEVICE_HOST = "10.0.0.10"
DEVICE_PORT = 1502


def make_device(*, read_from_aggregator: bool, device_id: int = 7) -> DeviceListItem:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return DeviceListItem(
        device_id=device_id,
        site_id=1001,
        name="bess-1",
        type="BESS",
        protocol="modbus_tcp",
        host=DEVICE_HOST,
        port=DEVICE_PORT,
        timeout=1.0,
        server_address=3,
        read_from_aggregator=read_from_aggregator,
        created_at=now,
        updated_at=now,
    )


class FakeConnect:
    """Stands in for services.modbus.session.can_connect: connects only to `reachable`."""

    def __init__(self) -> None:
        self.reachable: set[tuple[str, int]] = set()
        self.raises: Exception | None = None
        self.connected_to: list[tuple[str, int]] = []

    def __call__(self, endpoint: ModbusEndpoint, timeout_s: float) -> bool:
        self.connected_to.append((endpoint.host, endpoint.port))
        if self.raises is not None:
            raise self.raises
        return (endpoint.host, endpoint.port) in self.reachable


@pytest.fixture
def fake_client(monkeypatch: pytest.MonkeyPatch) -> FakeConnect:
    fake = FakeConnect()
    monkeypatch.setattr(health, "can_connect", fake)
    monkeypatch.setattr(health, "endpoint_gate", EndpointGate(sessions_per_endpoint=1))
    return fake


AGGREGATOR = (settings.modbus_host, settings.modbus_port)
AGGREGATOR_ENDPOINT = ModbusEndpoint(host=settings.modbus_host, port=settings.modbus_port)


async def check(device: DeviceListItem):
    return health._device_health(
        device, AGGREGATOR_ENDPOINT, await health._probe_endpoints([device], AGGREGATOR_ENDPOINT)
    )


class TestBothTargetsAreProbed:
    async def test_aggregator_and_device_probes_target_their_own_host(self, fake_client) -> None:
        fake_client.reachable = {AGGREGATOR}

        status = await check(make_device(read_from_aggregator=True))

        assert (status.aggregator.host, status.aggregator.port) == AGGREGATOR
        assert status.aggregator.reachable is True
        assert status.aggregator.latency_ms is not None
        assert (status.device.host, status.device.port) == (DEVICE_HOST, DEVICE_PORT)
        assert status.device.reachable is False
        assert status.device.latency_ms is None
        assert status.device.error == "TCP connection refused or timed out"


class TestTopLevelIsThePolledPath:
    async def test_aggregator_device_reports_the_aggregator_probe(self, fake_client) -> None:
        fake_client.reachable = {AGGREGATOR}

        status = await check(make_device(read_from_aggregator=True))

        assert (status.host, status.port, status.reachable) == (*AGGREGATOR, True)
        assert status.error is None

    async def test_direct_device_reports_its_own_probe(self, fake_client) -> None:
        fake_client.reachable = {AGGREGATOR}

        status = await check(make_device(read_from_aggregator=False))

        assert (status.host, status.port, status.reachable) == (DEVICE_HOST, DEVICE_PORT, False)
        assert status.error == status.device.error


class TestConnectError:
    async def test_exception_is_reported_without_latency(self, fake_client) -> None:
        fake_client.raises = OSError("name resolution failed")

        status = await check(make_device(read_from_aggregator=False))

        for probe in (status.aggregator, status.device):
            assert probe.reachable is False
            assert probe.latency_ms is None
            assert probe.error == "name resolution failed"


class TestEachEndpointIsProbedOnce:
    async def test_devices_sharing_an_endpoint_get_one_connection_to_it(self, fake_client) -> None:
        fake_client.reachable = {AGGREGATOR, (DEVICE_HOST, DEVICE_PORT)}
        devices = [
            make_device(read_from_aggregator=True, device_id=device_id) for device_id in (1, 2, 3)
        ]

        probes = await health._probe_endpoints(devices, AGGREGATOR_ENDPOINT)

        assert sorted(fake_client.connected_to) == sorted([AGGREGATOR, (DEVICE_HOST, DEVICE_PORT)])
        assert all(probe.reachable for probe in probes.values())


class TestABusyEndpoint:
    async def test_a_probe_reports_busy_instead_of_opening_a_second_session(
        self, fake_client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fake_client.reachable = {AGGREGATOR}
        gate = EndpointGate(sessions_per_endpoint=1)
        monkeypatch.setattr(health, "endpoint_gate", gate)

        async with gate.slot(AGGREGATOR_ENDPOINT):  # the poller's lane holds the only session
            probe = await health._probe(AGGREGATOR_ENDPOINT, timeout=0.01)

        assert fake_client.connected_to == []
        assert probe.reachable is False
        assert probe.error is not None and probe.error.startswith("Busy:")
