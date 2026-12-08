"""In-memory AskLimiter for tests: the same contract as the Postgres one
(tests/ask_limiter_contract.py)."""

import asyncio
import uuid
from datetime import datetime

from intelli_gateway.schemas.ask_limits import ASK_QUOTA_WINDOW, AskAdmission, AskLimits


class InMemoryAskLimiter:
    def __init__(self) -> None:
        self._started: dict[int, list[datetime]] = {}
        self._leases: dict[int, tuple[str, datetime]] = {}
        self._lock = asyncio.Lock()

    async def start(
        self, user_id: int, site_id: int, at: datetime, limits: AskLimits
    ) -> AskAdmission:
        del site_id
        async with self._lock:
            lease = self._leases.get(user_id)
            if lease is not None and lease[1] > at:
                return AskAdmission(allowed=False, refusal="busy", retry_at=lease[1])
            started = self._started.setdefault(user_id, [])
            if limits.quota_per_hour > 0:
                in_window = sorted(time for time in started if time > at - ASK_QUOTA_WINDOW)
                if len(in_window) >= limits.quota_per_hour:
                    frees_a_slot = in_window[len(in_window) - limits.quota_per_hour]
                    return AskAdmission(
                        allowed=False, refusal="quota", retry_at=frees_a_slot + ASK_QUOTA_WINDOW
                    )
            token = uuid.uuid4().hex
            started.append(at)
            self._leases[user_id] = (token, at + limits.lease)
            return AskAdmission(allowed=True, lease_token=token)

    async def finish(self, user_id: int, lease_token: str) -> None:
        async with self._lock:
            lease = self._leases.get(user_id)
            if lease is not None and lease[0] == lease_token:
                del self._leases[user_id]

    def running(self, user_id: int) -> bool:
        """For tests: whether the user holds a lease (expired or not)."""
        return user_id in self._leases
