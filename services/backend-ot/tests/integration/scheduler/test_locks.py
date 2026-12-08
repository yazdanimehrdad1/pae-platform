"""Integration tests for scheduler leader election against a real Redis (scheduler.locks).

Invariant guarded: the renew and release scripts compare the holder and act in one atomic
step, so a replica can extend or delete the leader lock only while it holds it. (The unit
tests fake Redis; only a real Redis runs the Lua.)
"""

from cache.connection import get_redis_client
from config import settings
from scheduler.locks import SchedulerLockManager, leader_lock_key


class TestLeaderLockScripts:
    async def test_only_one_replica_leads(self):
        replica_a = SchedulerLockManager(pod_id="replica-a")
        replica_b = SchedulerLockManager(pod_id="replica-b")

        assert await replica_a.acquire_leader_lock() is True
        assert await replica_b.acquire_leader_lock() is False
        assert await replica_a.is_leader() is True

    async def test_the_holder_renews_its_ttl(self):
        redis_client = await get_redis_client()
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        await redis_client.expire(leader_lock_key(), 3)

        assert await replica_a.renew_leader_lock() is True
        assert await redis_client.ttl(leader_lock_key()) > 3

    async def test_a_replica_cannot_renew_a_lock_another_one_took(self):
        redis_client = await get_redis_client()
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        # replica-a's lock expired and replica-b took it, with a short TTL
        await redis_client.set(leader_lock_key(), "replica-b", ex=7)

        assert await replica_a.renew_leader_lock() is False
        assert await redis_client.get(leader_lock_key()) == "replica-b"
        assert await redis_client.ttl(leader_lock_key()) <= 7

    async def test_a_replica_cannot_release_a_lock_another_one_took(self):
        redis_client = await get_redis_client()
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()
        await redis_client.set(leader_lock_key(), "replica-b", ex=settings.scheduler_leader_lock_ttl)

        await replica_a.release_leader_lock()

        assert await redis_client.get(leader_lock_key()) == "replica-b"

    async def test_the_holder_releases(self):
        redis_client = await get_redis_client()
        replica_a = SchedulerLockManager(pod_id="replica-a")
        await replica_a.acquire_leader_lock()

        await replica_a.release_leader_lock()

        assert await redis_client.exists(leader_lock_key()) == 0
