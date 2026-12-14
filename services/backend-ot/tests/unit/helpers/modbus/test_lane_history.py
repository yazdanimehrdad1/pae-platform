"""Unit tests for what the poller remembers between cycles (helpers.modbus.lane_history).

Invariants guarded: an endpoint is read every cycle until it fails to connect N cycles in a row,
then only every K-th cycle, and every cycle again as soon as it connects; one endpoint's failures
never back off another; a device whose read failed is read last next cycle, until it reads cleanly.
"""

from helpers.modbus.lane_history import LaneHistory
from schemas.internal_models import DeviceReadResult, LaneResult, ModbusEndpoint

RTAC = ModbusEndpoint(host="192.168.168.201", port=502)
FLYWHEEL = ModbusEndpoint(host="192.168.168.226", port=502)
FAILURES_BEFORE_BACKOFF = 3
BACKOFF_CYCLES = 5


def history() -> LaneHistory:
    return LaneHistory(
        failures_before_backoff=FAILURES_BEFORE_BACKOFF, backoff_cycles=BACKOFF_CYCLES
    )


def lane_result(
    endpoint: ModbusEndpoint,
    connected: bool,
    failed_devices: frozenset[int] = frozenset(),
    devices: tuple[int, ...] = (),
) -> LaneResult:
    return LaneResult(
        endpoint=endpoint,
        connected=connected,
        devices=[
            DeviceReadResult(device_id=device_id, had_read_error=device_id in failed_devices)
            for device_id in devices
        ],
    )


def cycles_read(
    lane_history: LaneHistory, endpoint: ModbusEndpoint, cycles: int, connects: bool
) -> list[bool]:
    turns = []
    for _ in range(cycles):
        turn = lane_history.take_turn(endpoint)
        turns.append(turn)
        if turn:
            lane_history.record(lane_result(endpoint, connected=connects))
    return turns


class TestDeadEndpointBackoff:
    def test_read_every_cycle_until_n_failures_then_every_kth_cycle(self):
        turns = cycles_read(history(), RTAC, cycles=13, connects=False)

        assert turns == [True] * 3 + [False] * 4 + [True] + [False] * 4 + [True]

    def test_read_every_cycle_again_once_it_connects(self):
        lane_history = history()
        cycles_read(lane_history, RTAC, cycles=8, connects=False)  # backed off; the 8th cycle reads

        lane_history.record(lane_result(RTAC, connected=True))

        assert cycles_read(lane_history, RTAC, cycles=3, connects=True) == [True, True, True]

    def test_fewer_than_n_failures_never_back_off(self):
        lane_history = history()
        cycles_read(lane_history, RTAC, cycles=2, connects=False)
        lane_history.record(lane_result(RTAC, connected=True))

        assert cycles_read(lane_history, RTAC, cycles=2, connects=False) == [True, True]
        assert lane_history.take_turn(RTAC)

    def test_another_endpoint_is_not_backed_off(self):
        lane_history = history()
        cycles_read(lane_history, RTAC, cycles=4, connects=False)

        assert lane_history.take_turn(FLYWHEEL)


class TestReadLast:
    def test_a_device_whose_read_failed_is_read_last_until_it_reads_cleanly(self):
        lane_history = history()

        lane_history.record(lane_result(RTAC, True, failed_devices=frozenset({2}), devices=(1, 2)))
        assert lane_history.read_last == frozenset({2})

        lane_history.record(lane_result(RTAC, True, devices=(1, 2)))
        assert lane_history.read_last == frozenset()
