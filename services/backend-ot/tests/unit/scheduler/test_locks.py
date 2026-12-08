"""Unit tests for scheduler leader election (scheduler.locks).

Invariants guarded:
- A replica renews or releases the leader lock only while it holds it; it never extends or
  deletes a lock another replica took (the scripts' compare-then-act runs atomically in Redis;
  tests/integration/scheduler/test_locks.py checks that against a real Redis).
- The lock key is scoped by CACHE_KEY_PREFIX and sits outside the `<prefix>:*` cache namespace
  the cache admin API clears.
- A replica's name is POD_NAME, else its host name; never a shared placeholder.
"""

import pytest

import scheduler.locks as locks
from config import settings
from scheduler.locks import (
    RELEASE_IF_HOLDER_SCRIPT,
    RENEW_IF_HOLDER_SCRIPT,
    SchedulerIdentityError,
    SchedulerLockManager,
    get_pod_identifier,
    leader_lock_key,
)


class FakeRedis:
    """Just enough of a Redis client for the lock: string keys with a TTL, and the two scripts."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    async def set(self, key: str, value: str, nx: bool = False, ex: int | None = None) -> bool:
        if nx and key in self.values:
            return False
        self.values[key] = value
        if ex is not None:
            self.ttls[key] = ex
        return True

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def eval(self, script: str, numkeys: int, *keys_and_args: str | int) -> int:
        assert numkeys == 1
        key, holder, *rest = keys_and_args
        if self.values.get(str(key)) != holder:
            return 0
        if script == RENEW_IF_HOLDER_SCRIPT:
            self.ttls[str(key)] = int(rest[0])
            return 1
        if script == RELEASE_IF_HOLDER_SCRIPT:
            del self.values[str(key)]
            self.ttls.pop(str(key), None)
            return 1
        raise AssertionError("unexpected script")


@pytest.fixture
def fake_redis(monkeypatch: pytest.MonkeyPatch) -> FakeRedis:
    redis = FakeRedis()

    async def get_fake_redis_client() -> FakeRedis:
        return redis

    monkeypatch.setattr(locks, "get_redis_client", get_fake_redis_client)
    return redis


class TestLeaderLockKey:
    def test_the_key_is_scoped_by_the_cache_prefix(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "cache_key_prefix", "pae_dev")

        assert leader_lock_key() == "scheduler:pae_dev:leader"

    def test_the_key_is_outside_the_namespace_the_cache_api_clears(self):
        assert not leader_lock_key().startswith(f"{settings.cache_key_prefix}:")


class TestPodIdentifier:
    def test_pod_name_wins(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "pod_name", "backend-ot-0")
        monkeypatch.setattr(locks.socket, "gethostname", lambda: "container-id")

        assert get_pod_identifier() == "backend-ot-0"

    def test_without_pod_name_the_host_name_is_used(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "pod_name", "")
        monkeypatch.setattr(locks.socket, "gethostname", lambda: "container-id")

        assert get_pod_identifier() == "container-id"

    def test_no_name_at_all_is_refused(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(settings, "pod_name", "")
        monkeypatch.setattr(locks.socket, "gethostname", lambda: "")

        with pytest.raises(SchedulerIdentityError):
            get_pod_identifier()


class TestAcquire:
    async def test_the_first_replica_becomes_leader(self, fake_redis: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")

        assert await replica_a.acquire_leader_lock() is True
        assert fake_redis.values[leader_lock_key()] == "replica-a"
        assert fake_redis.ttls[leader_lock_key()] == settings.scheduler_leader_lock_ttl

    async def test_a_second_replica_does_not(self, fake_redis: FakeRedis):
        await SchedulerLockManager(pod_id="replica-a").acquire_leader_lock()
        replica_b = SchedulerLockManager(pod_id="replica-b")

        assert await replica_b.acquire_leader_lock() is False
        assert await replica_b.is_leader() is False
        assert fake_redis.values[leader_lock_key()] == "replica-a"


class TestRenew:
    async def test_the_holder_renews(self, fake_redis: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        fake_redis.ttls[leader_lock_key()] = 3  # nearly expired

        assert await replica_a.renew_leader_lock() is True
        assert fake_redis.ttls[leader_lock_key()] == settings.scheduler_leader_lock_ttl

    async def test_a_replica_whose_lock_was_taken_does_not_extend_it(self, fake_redis: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        # replica-a's lock expired and replica-b took it
        fake_redis.values[leader_lock_key()] = "replica-b"
        fake_redis.ttls[leader_lock_key()] = 7

        assert await replica_a.renew_leader_lock() is False
        assert await replica_a.is_leader() is False
        assert fake_redis.ttls[leader_lock_key()] == 7

    async def test_an_expired_lock_is_not_renewed(self, fake_redis: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        fake_redis.values.clear()

        assert await replica_a.renew_leader_lock() is False
        assert leader_lock_key() not in fake_redis.values


class TestRelease:
    async def test_the_holder_releases(self, fake_redis: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()

        await replica_a.release_leader_lock()

        assert leader_lock_key() not in fake_redis.values
        assert await replica_a.is_leader() is False

    async def test_a_replica_never_deletes_another_replicas_lock(self, fake_redis: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        fake_redis.values[leader_lock_key()] = "replica-b"

        await replica_a.release_leader_lock()

        assert fake_redis.values[leader_lock_key()] == "replica-b"


class TestRedisDown:
    """Redis unreachable: every lock call answers 'not leader' instead of raising, so the
    scheduler stops polling rather than crashing, and retries once Redis is back."""

    @pytest.fixture
    def redis_state(self, monkeypatch: pytest.MonkeyPatch) -> FakeRedis:
        redis = FakeRedis()
        self.redis_is_down = False

        async def get_redis_client_or_fail() -> FakeRedis:
            if self.redis_is_down:
                raise ConnectionError("redis unreachable")
            return redis

        monkeypatch.setattr(locks, "get_redis_client", get_redis_client_or_fail)
        return redis

    async def test_acquire_fails_closed(self, redis_state: FakeRedis):
        self.redis_is_down = True
        replica_a = SchedulerLockManager(pod_id="replica-a")

        assert await replica_a.acquire_leader_lock() is False
        assert await replica_a.is_leader() is False

    async def test_a_leader_loses_leadership_when_redis_goes_down(self, redis_state: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        assert await replica_a.acquire_leader_lock() is True

        self.redis_is_down = True

        assert await replica_a.renew_leader_lock() is False
        assert await replica_a.is_leader() is False

    async def test_release_does_not_raise(self, redis_state: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        self.redis_is_down = True

        await replica_a.release_leader_lock()

    async def test_leadership_is_taken_again_once_redis_is_back(self, redis_state: FakeRedis):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        self.redis_is_down = True
        assert await replica_a.acquire_leader_lock() is False

        self.redis_is_down = False

        assert await replica_a.acquire_leader_lock() is True
        assert await replica_a.is_leader() is True
