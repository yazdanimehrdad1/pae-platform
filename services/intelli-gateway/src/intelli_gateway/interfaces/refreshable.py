"""What a periodic forecast refresh job runs (solar_forecast/scheduler.py): the PV and the load
forecast services both fit."""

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
