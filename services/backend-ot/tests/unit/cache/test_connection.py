"""Unit tests for the Redis client's retry policy (cache.connection.build_redis_client).

Invariant guarded: the client retries a failed command only REDIS_RETRIES times, with backoff
capped at REDIS_RETRY_BACKOFF_CAP_S, never redis-py's default of 10 retries, which made every
Redis call wait ~30 s while Redis was down (startup, /readyz and the scheduler all stalled).
Building the client opens no connection.
"""

import pytest

from cache.connection import build_redis_client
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
