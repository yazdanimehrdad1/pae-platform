"""Unit tests for the per-endpoint session gate (services.modbus.endpoint_gate).

Invariants guarded: never more holders of one endpoint than its session limit; other endpoints
are not held up; a caller with a wait limit gets False (and must not connect) when no slot frees
up in time, and gets the slot once one does.
"""

import asyncio

from schemas.internal_models import ModbusEndpoint
from services.modbus.endpoint_gate import EndpointGate

RTAC = ModbusEndpoint(host="192.168.168.201", port=502)
FLYWHEEL = ModbusEndpoint(host="192.168.168.226", port=502)


class TestSessionLimit:
    async def test_never_more_holders_than_the_limit(self):
        gate = EndpointGate(sessions_per_endpoint=2)
        holders = 0
        most_holders = 0

        async def hold() -> None:
            nonlocal holders, most_holders
            async with gate.slot(RTAC) as acquired:
                assert acquired
                holders += 1
                most_holders = max(most_holders, holders)
                await asyncio.sleep(0)
                await asyncio.sleep(0)
                holders -= 1

        await asyncio.gather(*[hold() for _ in range(6)])

        assert most_holders == 2

    async def test_another_endpoint_is_not_held_up(self):
        gate = EndpointGate(sessions_per_endpoint=1)

        async with gate.slot(RTAC):
            async with gate.slot(FLYWHEEL, wait_s=0.01) as acquired:
                assert acquired


class TestWaitLimit:
    async def test_no_free_slot_in_time_yields_false(self):
        gate = EndpointGate(sessions_per_endpoint=1)

        async with gate.slot(RTAC):
            async with gate.slot(RTAC, wait_s=0.01) as acquired:
                assert not acquired

    async def test_a_refused_waiter_takes_no_slot(self):
        gate = EndpointGate(sessions_per_endpoint=1)

        async with gate.slot(RTAC):
            async with gate.slot(RTAC, wait_s=0.01):
                pass

        async with gate.slot(RTAC, wait_s=0.01) as acquired:
            assert acquired

    async def test_a_waiter_gets_the_slot_once_it_is_released(self):
        gate = EndpointGate(sessions_per_endpoint=1)
        released = asyncio.Event()

        async def holder() -> None:
            async with gate.slot(RTAC):
                await released.wait()

        holding = asyncio.create_task(holder())
        await asyncio.sleep(0)

        async def waiter() -> bool:
            async with gate.slot(RTAC, wait_s=5.0) as acquired:
                return acquired

        waiting = asyncio.create_task(waiter())
        await asyncio.sleep(0)
        released.set()

        assert await waiting
        await holding
