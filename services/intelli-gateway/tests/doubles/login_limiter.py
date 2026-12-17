"""In-memory LoginLimiter for tests: the same contract as the Postgres one
(tests/login_limiter_contract.py)."""

import asyncio
from datetime import datetime

from intelli_gateway.schemas.login_limits import LoginAdmission, LoginLimits


class InMemoryLoginLimiter:
    def __init__(self) -> None:
        # (account_key, client_ip, attempted_at)
        self._attempts: list[tuple[str, str, datetime]] = []
        self._lock = asyncio.Lock()

    async def start(
        self, account_key: str, client_ip: str, at: datetime, limits: LoginLimits
    ) -> LoginAdmission:
        since = at - limits.window
        async with self._lock:
            self._attempts = [attempt for attempt in self._attempts if attempt[2] > since]
            retry_at: datetime | None = None
            for position, value, limit in (
                (0, account_key, limits.max_per_account),
                (1, client_ip, limits.max_per_ip),
            ):
                times = sorted(
                    attempt[2] for attempt in self._attempts if attempt[position] == value
                )
                if len(times) >= limit:
                    frees_a_slot = times[len(times) - limit] + limits.window
                    retry_at = frees_a_slot if retry_at is None else max(retry_at, frees_a_slot)
            if retry_at is not None:
                return LoginAdmission(allowed=False, retry_at=retry_at)
            self._attempts.append((account_key, client_ip, at))
            return LoginAdmission(allowed=True)

    async def succeeded(self, account_key: str) -> None:
        async with self._lock:
            self._attempts = [attempt for attempt in self._attempts if attempt[0] != account_key]
