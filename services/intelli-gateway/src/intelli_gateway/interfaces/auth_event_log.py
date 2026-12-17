"""The auth event log: logins, logouts and account changes (never passwords, codes or tokens),
kept AUDIT_EVENTS_RETENTION_DAYS (30) and pruned daily. Implementations: Postgres
(services/postgres/auth_event_log.py) and in memory (tests/doubles/)."""

from datetime import datetime
from typing import Protocol

from intelli_gateway.schemas.users import AuthEvent, StoredAuthEvent


class AuthEventLog(Protocol):
    async def record(self, event: AuthEvent) -> None: ...

    async def list_events(
        self, before_id: int | None = None, limit: int = 100
    ) -> list[StoredAuthEvent]:
        """Newest first; `before_id` pages back."""
        ...

    async def prune_older_than(self, cutoff: datetime) -> int:
        """Deletes the events that occurred before `cutoff`; returns how many."""
        ...
