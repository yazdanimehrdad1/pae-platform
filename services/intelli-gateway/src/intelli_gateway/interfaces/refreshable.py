"""What the periodic jobs run (utils/refresh_job.py): the PV and the load forecast services are
Refreshable; the site profile service is Syncable; the auth service (its event log) is
Prunable."""

from collections.abc import Sequence
from typing import Protocol


class SiteOutcome(Protocol):
    @property
    def site_id(self) -> int: ...

    @property
    def ok(self) -> bool: ...


class RefreshOutcome(Protocol):
    @property
    def sites(self) -> Sequence[SiteOutcome]: ...


class Refreshable(Protocol):
    async def refresh(self) -> RefreshOutcome: ...


class Syncable(Protocol):
    async def sync_all(self) -> object: ...


class Prunable(Protocol):
    async def prune_events(self) -> int:
        """Deletes what is past its retention; returns how many."""
        ...
