"""What the poller remembers between cycles, in memory (a restart forgets it).

- A dead endpoint: after `failures_before_backoff` cycles in a row without connecting, it is tried
  only every `backoff_cycles`-th cycle, until it connects again. Logged once each way.
- Devices whose read failed last cycle: the planner reads them last (build_poll_cycle's read_last).
"""

from logger import get_logger
from schemas.internal_models import LaneResult, ModbusEndpoint

logger = get_logger(__name__)


class LaneHistory:
    def __init__(self, failures_before_backoff: int, backoff_cycles: int) -> None:
        self._failures_before_backoff = failures_before_backoff
        self._backoff_cycles = backoff_cycles
        self._connect_failures: dict[ModbusEndpoint, int] = {}
        self._cycles_skipped: dict[ModbusEndpoint, int] = {}
        self._devices_read_last: set[int] = set()

    @property
    def read_last(self) -> frozenset[int]:
        """Devices with a failed read in their last cycle."""
        return frozenset(self._devices_read_last)

    def take_turn(self, endpoint: ModbusEndpoint) -> bool:
        """Whether to read the endpoint this cycle (call once per endpoint per cycle)."""
        if self._connect_failures.get(endpoint, 0) < self._failures_before_backoff:
            return True
        skipped = self._cycles_skipped.get(endpoint, 0) + 1
        if skipped >= self._backoff_cycles:
            self._cycles_skipped[endpoint] = 0
            return True
        self._cycles_skipped[endpoint] = skipped
        return False

    def record(self, result: LaneResult) -> None:
        """Remember how the endpoint's lane went this cycle."""
        endpoint = result.endpoint
        for device in result.devices:
            if device.had_read_error:
                self._devices_read_last.add(device.device_id)
            else:
                self._devices_read_last.discard(device.device_id)

        failures = self._connect_failures.get(endpoint, 0)
        if result.connected:
            if failures >= self._failures_before_backoff:
                logger.info("Modbus endpoint %s connects again: read every cycle", endpoint.label)
            self._connect_failures.pop(endpoint, None)
            self._cycles_skipped.pop(endpoint, None)
            return
        failures += 1
        self._connect_failures[endpoint] = failures
        if failures == self._failures_before_backoff:
            logger.warning(
                "Modbus endpoint %s failed to connect %d cycles in a row: trying it every %d cycles",
                endpoint.label,
                failures,
                self._backoff_cycles,
            )
