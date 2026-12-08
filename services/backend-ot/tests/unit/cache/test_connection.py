"""Unit tests for the Redis client's retry policy (cache.connection.build_redis_client).

Invariant guarded: the client retries a failed command only REDIS_RETRIES times, with backoff
capped at REDIS_RETRY_BACKOFF_CAP_S, never redis-py's default of 10 retries, which made every
Redis call wait ~30 s while Redis was down (startup, /readyz and the scheduler all stalled).
Building the client opens no connection.

Also the shared client's lifecycle: built once and reused, rebuilt after close, and the health
check is False (never raises) while Redis is down. build_redis_client is replaced with a fake.
"""

import pytest
import redis

import cache.connection as connection
from cache.connection import (
    build_redis_client,
    check_redis_health,
    close_redis_client,
    get_redis_client,
)
from config import settings


class TestRetryPolicy:
    def test_retries_come_from_the_setting(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "redis_retries", 2)

        client = build_redis_client()

        assert client.get_retry().get_retries() == 2

    def test_backoff_is_capped_by_the_setting(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "redis_retry_backoff_cap_s", 0.25)

        backoff = build_redis_client().get_retry()._backoff

        assert max(backoff.compute(failures) for failures in range(1, 20)) == 0.25

    def test_the_default_fails_fast(self):
        assert settings.redis_retries <= 2
        assert settings.redis_retry_backoff_cap_s <= 1.0


class FakeRedisClient:
    """Stands in for the client build_redis_client makes: ping succeeds or raises, aclose is counted."""

    def __init__(self, ping_error: Exception | None = None) -> None:
        self.ping_error = ping_error
        self.ping_calls = 0
        self.close_calls = 0

    async def ping(self) -> bool:
        self.ping_calls += 1
        if self.ping_error is not None:
            raise self.ping_error
        return True

    async def aclose(self) -> None:
        self.close_calls += 1


class ClientFactory:
    """Replaces build_redis_client: hands out the given clients in order and counts the builds."""

    def __init__(self, *clients: FakeRedisClient) -> None:
        self.clients = list(clients)
        self.builds = 0

    def __call__(self) -> FakeRedisClient:
        self.builds += 1
        return self.clients.pop(0)


@pytest.fixture
def no_shared_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(connection, "_redis_client", None)


def install_factory(monkeypatch: pytest.MonkeyPatch, *clients: FakeRedisClient) -> ClientFactory:
    factory = ClientFactory(*clients)
    monkeypatch.setattr(connection, "build_redis_client", factory)
    return factory


@pytest.mark.usefixtures("no_shared_client")
class TestSharedClient:
    async def test_the_client_is_built_once_and_reused(self, monkeypatch: pytest.MonkeyPatch):
        client = FakeRedisClient()
        factory = install_factory(monkeypatch, client)

        first = await get_redis_client()
        second = await get_redis_client()

        assert first is client and second is client
        assert factory.builds == 1
        assert client.ping_calls == 1

    async def test_redis_down_raises_and_recovers_once_redis_is_back(self, monkeypatch: pytest.MonkeyPatch):
        client = FakeRedisClient(ping_error=redis.ConnectionError("refused"))
        install_factory(monkeypatch, client)

        with pytest.raises(redis.ConnectionError):
            await get_redis_client()

        client.ping_error = None  # Redis is back; the client reconnects on its next command
        assert await check_redis_health() is True

    async def test_close_releases_the_client_and_the_next_call_builds_a_new_one(self, monkeypatch: pytest.MonkeyPatch):
        first, second = FakeRedisClient(), FakeRedisClient()
        factory = install_factory(monkeypatch, first, second)
        await get_redis_client()

        await close_redis_client()

        assert first.close_calls == 1
        assert await get_redis_client() is second
        assert factory.builds == 2

    async def test_close_without_a_client_does_nothing(self, monkeypatch: pytest.MonkeyPatch):
        factory = install_factory(monkeypatch)

        await close_redis_client()

        assert factory.builds == 0


@pytest.mark.usefixtures("no_shared_client")
class TestHealthCheck:
    async def test_healthy_when_ping_answers(self, monkeypatch: pytest.MonkeyPatch):
        install_factory(monkeypatch, FakeRedisClient())

        assert await check_redis_health() is True

    async def test_unhealthy_when_redis_is_down(self, monkeypatch: pytest.MonkeyPatch):
        install_factory(monkeypatch, FakeRedisClient(ping_error=redis.ConnectionError("refused")))

        assert await check_redis_health() is False
