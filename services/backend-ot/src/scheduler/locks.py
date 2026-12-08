"""
Redis-based leader election for the scheduler: only the replica holding the leader lock runs
the scheduled jobs.

Every check-and-change on the lock is one atomic Redis script (compare the holder, then act),
so a replica can never renew or delete a lock that another replica has taken in between.
Jobs need no lock of their own: APScheduler's max_instances=1 (scheduler.engine.add_job)
already keeps one job from overlapping itself, and only the leader runs jobs at all.
"""

import asyncio
import socket

from cache.connection import check_redis_health, get_redis_client
from config import settings
from logger import get_logger

logger = get_logger(__name__)

# Renew (re-set the TTL) only if this pod still holds the lock. Returns 1 if renewed, else 0.
RENEW_IF_HOLDER_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('expire', KEYS[1], ARGV[2])
end
return 0
"""

# Delete only if this pod still holds the lock. Returns 1 if deleted, else 0.
RELEASE_IF_HOLDER_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('del', KEYS[1])
end
return 0
"""


class SchedulerIdentityError(RuntimeError):
    """The replica has no name, so leader election can't tell it apart from the others."""


def leader_lock_key() -> str:
    """
    The leader lock's Redis key, scoped by CACHE_KEY_PREFIX so environments sharing a Redis
    don't compete for one leader. It is deliberately outside the `<prefix>:*` cache namespace,
    which the cache admin API clears.
    """
    return f"scheduler:{settings.cache_key_prefix}:leader"


def get_pod_identifier() -> str:
    """
    This replica's name in leader election: POD_NAME if set, else the host name (the container
    id under Docker). Never a shared placeholder: two replicas with the same name would both
    believe they lead.

    Raises:
        SchedulerIdentityError: neither POD_NAME nor a host name is available.
    """
    pod_id = settings.pod_name or socket.gethostname()
    if not pod_id:
        raise SchedulerIdentityError("No POD_NAME and no host name: set POD_NAME")
    return pod_id


class SchedulerLockManager:
    """
    Manages the leader lock for scheduler leader election.
    """

    def __init__(self, pod_id: str | None = None):
        self.pod_id = pod_id or get_pod_identifier()
        self._is_leader = False
        self._heartbeat_task: asyncio.Task | None = None

    async def acquire_leader_lock(self) -> bool:
        """
        Attempt to acquire the leader lock.

        Returns:
            True if lock acquired, False otherwise
        """
        try:
            redis_client = await get_redis_client()

            # Use SET NX EX for atomic lock acquisition
            result = await redis_client.set(
                leader_lock_key(),
                self.pod_id,
                nx=True,  # Only set if not exists
                ex=settings.scheduler_leader_lock_ttl  # Expiration in seconds
            )

            if result:
                self._is_leader = True
                logger.info(f"Acquired scheduler leadership (pod: {self.pod_id})")
                return True
            else:
                # Check if we're already the leader (lock exists with our ID)
                current_leader = await redis_client.get(leader_lock_key())
                if current_leader == self.pod_id:
                    self._is_leader = True
                    logger.debug(f"Already leader (pod: {self.pod_id})")
                    return True
                else:
                    self._is_leader = False
                    logger.debug(f"Failed to acquire leadership - current leader: {current_leader!s}")
                    return False

        except Exception as e:
            logger.error(f"Error acquiring leader lock: {e}")
            self._is_leader = False
            return False

    async def renew_leader_lock(self) -> bool:
        """
        Renew the leader lock TTL, atomically and only if this pod still holds it.

        Returns:
            True if renewed, False if the lock expired or another pod holds it
        """
        try:
            redis_client = await get_redis_client()
            renewed = await redis_client.eval(
                RENEW_IF_HOLDER_SCRIPT,
                1,
                leader_lock_key(),
                self.pod_id,
                settings.scheduler_leader_lock_ttl,
            )

            if renewed == 1:
                logger.debug(f"Renewed scheduler leadership (pod: {self.pod_id})")
                return True

            self._is_leader = False
            logger.warning(
                f"Lost scheduler leadership (pod: {self.pod_id}): the lock expired or another pod holds it"
            )
            return False

        except Exception as e:
            logger.error(f"Error renewing leader lock: {e}")
            self._is_leader = False
            return False

    async def is_leader(self) -> bool:
        """
        Check if this pod is currently the leader.

        Returns:
            True if we're the leader, False otherwise
        """
        if not self._is_leader:
            return False

        try:
            redis_client = await get_redis_client()
            current_leader = await redis_client.get(leader_lock_key())

            if current_leader == self.pod_id:
                return True
            else:
                self._is_leader = False
                return False

        except Exception as e:
            logger.warning(f"Error checking leader status: {e}")
            self._is_leader = False
            return False

    async def release_leader_lock(self) -> None:
        """
        Release the leader lock (called on shutdown), atomically and only if this pod holds it.
        """
        try:
            redis_client = await get_redis_client()
            released = await redis_client.eval(
                RELEASE_IF_HOLDER_SCRIPT,
                1,
                leader_lock_key(),
                self.pod_id,
            )
            if released == 1:
                logger.info(f"Released scheduler leadership (pod: {self.pod_id})")

            self._is_leader = False

        except Exception as e:
            logger.error(f"Error releasing leader lock: {e}")

    async def start_heartbeat(self) -> None:
        """
        Start the heartbeat task to renew leader lock periodically.
        """
        if self._heartbeat_task and not self._heartbeat_task.done():
            logger.warning("Heartbeat task already running")
            return

        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info("Started scheduler heartbeat task")

    async def stop_heartbeat(self) -> None:
        """
        Stop the heartbeat task.
        """
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            logger.info("Stopped scheduler heartbeat task")

    async def _heartbeat_loop(self) -> None:
        """
        Background task that renews leader lock periodically.
        """
        while True:
            try:
                await asyncio.sleep(settings.scheduler_heartbeat_interval)

                if not await check_redis_health():
                    logger.warning("Redis unavailable, stopping heartbeat")
                    self._is_leader = False
                    # Wait and retry
                    await asyncio.sleep(settings.scheduler_leader_retry_interval)
                    continue

                if self._is_leader:
                    renewed = await self.renew_leader_lock()
                    if not renewed:
                        # Lost leadership, try to reacquire
                        logger.info("Attempting to reacquire leadership")
                        await self.acquire_leader_lock()
                else:
                    # Not leader, try to acquire
                    await self.acquire_leader_lock()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")
                await asyncio.sleep(settings.scheduler_heartbeat_interval)


# Global lock manager instance
lock_manager = SchedulerLockManager()
