"""Open-Meteo's client-side rate limiter (`_RateLimiter` in services/open_meteo/provider.py).

Invariant guarded: at most `max_calls` requests start in any 60 s window; a request over the
limit waits exactly until the oldest one in the window is 60 s old (a call exactly 60 s old no
longer counts); concurrent callers queue behind each other.

No real time passes: the limiter's own `monotonic` seam is a fake clock, and asyncio.sleep (which
the limiter has no seam for) is patched for the test to advance that clock instead of waiting.
"""

import asyncio

import pytest

from intelli_gateway.services.open_meteo import provider as provider_module
from intelli_gateway.services.open_meteo.provider import (
    _RateLimiter,  # pyright: ignore[reportPrivateUsage]
)


class FakeTime:
    def __init__(self) -> None:
        self.now = 1_000.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    async def sleep(self, delay: float) -> None:
        self.sleeps.append(delay)
        self.now += delay


@pytest.fixture
def fake_time(monkeypatch: pytest.MonkeyPatch) -> FakeTime:
    time = FakeTime()
    monkeypatch.setattr(provider_module.asyncio, "sleep", time.sleep)
    return time


def limiter(max_calls: int, time: FakeTime) -> _RateLimiter:
    return _RateLimiter(max_calls, monotonic=time.monotonic)


class TestRateLimiter:
    async def test_calls_within_the_limit_do_not_wait(self, fake_time: FakeTime) -> None:
        rate = limiter(3, fake_time)
        for _ in range(3):
            await rate.acquire()
        assert fake_time.sleeps == []

    async def test_a_call_over_the_limit_waits_for_the_oldest_to_leave(
        self, fake_time: FakeTime
    ) -> None:
        rate = limiter(3, fake_time)
        for _ in range(3):
            await rate.acquire()
            fake_time.now += 10.0
        start = fake_time.now  # 30 s after the first call
        await rate.acquire()
        assert fake_time.sleeps == [pytest.approx(30.0)]  # pyright: ignore[reportUnknownMemberType]
        assert fake_time.now == pytest.approx(start + 30.0)  # pyright: ignore[reportUnknownMemberType]
        # The window now holds the calls at 10 s, 20 s and 60 s: the next waits for 10 s's.
        await rate.acquire()
        assert fake_time.sleeps[-1] == pytest.approx(10.0)  # pyright: ignore[reportUnknownMemberType]

    async def test_a_call_exactly_60_s_old_no_longer_counts(self, fake_time: FakeTime) -> None:
        rate = limiter(1, fake_time)
        await rate.acquire()
        fake_time.now += 60.0
        await rate.acquire()
        assert fake_time.sleeps == []

    async def test_just_inside_the_window_still_counts(self, fake_time: FakeTime) -> None:
        rate = limiter(1, fake_time)
        await rate.acquire()
        fake_time.now += 59.5
        await rate.acquire()
        assert fake_time.sleeps == [pytest.approx(0.5)]  # pyright: ignore[reportUnknownMemberType]

    async def test_concurrent_callers_queue_one_window_apart(self, fake_time: FakeTime) -> None:
        rate = limiter(1, fake_time)
        start = fake_time.now
        await asyncio.gather(rate.acquire(), rate.acquire(), rate.acquire())
        assert fake_time.sleeps == [pytest.approx(60.0), pytest.approx(60.0)]  # pyright: ignore[reportUnknownMemberType]
        assert fake_time.now == pytest.approx(start + 120.0)  # pyright: ignore[reportUnknownMemberType]
