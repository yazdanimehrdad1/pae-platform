"""InMemoryAuthEventLog: the auth event log in process memory, for tests."""

from datetime import datetime

from intelli_gateway.schemas.users import AuthEvent, StoredAuthEvent


class InMemoryAuthEventLog:
    def __init__(self) -> None:
        self.events: list[StoredAuthEvent] = []
        self._last_id = 0  # ids keep increasing after a prune, as in Postgres

    async def record(self, event: AuthEvent) -> None:
        self._last_id += 1
        self.events.append(StoredAuthEvent(id=self._last_id, **event.model_dump()))

    async def list_events(
        self, before_id: int | None = None, limit: int = 100
    ) -> list[StoredAuthEvent]:
        newest_first = sorted(self.events, key=lambda event: event.id, reverse=True)
        if before_id is not None:
            newest_first = [event for event in newest_first if event.id < before_id]
        return newest_first[:limit]

    async def prune_older_than(self, cutoff: datetime) -> int:
        kept = [event for event in self.events if event.occurred_at >= cutoff]
        pruned = len(self.events) - len(kept)
        self.events = kept
        return pruned

    def actions(self) -> list[str]:
        return [event.action for event in self.events]
