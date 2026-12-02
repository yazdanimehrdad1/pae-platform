"""Where the load forecast reads a site's measured load. Implementation: backend-ot
(services/backend_ot/load_history.py); tests use tests/doubles/load_forecast.py."""

from datetime import datetime
from typing import Protocol

from intelli_gateway.schemas.load_forecast import LoadPointInfo, LoadSample


class LoadHistorySource(Protocol):
    async def point(self, site_id: int, device_id: int, point_id: int) -> LoadPointInfo | None:
        """The point's device, name and unit; None if it isn't a native or virtual point of
        that device in that site."""
        ...

    async def site_timezone(self, site_id: int) -> str | None:
        """The site's IANA timezone; None for an unknown site."""
        ...

    async def history(
        self, site_id: int, device_id: int, point_id: int, start: datetime, end: datetime
    ) -> list[LoadSample]:
        """15-minute means in kW over [start, end), oldest first; intervals without readings
        are left out."""
        ...

    async def aclose(self) -> None: ...
