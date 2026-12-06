"""Per-user ask limits, shared by every instance of the service. Postgres in the service
(services/postgres/ask_limiter.py); in memory in tests (tests/doubles/ask_limiter.py). Both pass
tests/ask_limiter_contract.py."""

from datetime import datetime
from typing import Protocol

from intelli_gateway.schemas.ask_limits import AskAdmission, AskLimits


class AskLimiter(Protocol):
    async def start(
        self, user_id: int, site_id: int, at: datetime, limits: AskLimits
    ) -> AskAdmission:
        """Atomically, for this user: refuse ("busy") while another ask holds an unexpired
        lease; refuse ("quota") when `limits.quota_per_hour` asks started in the hour before
        `at`; otherwise record the ask (kept as a usage log) and take the lease until
        `at + limits.lease`."""
        ...

    async def finish(self, user_id: int, lease_token: str) -> None:
        """Releases the lease if it is still this token's (a later ask's lease is kept). Never
        raises for a database failure: the lease then expires by itself."""
        ...
