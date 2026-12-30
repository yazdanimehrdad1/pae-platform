"""A source of utility rates (electricity tariffs): OpenEI's URDB now (services/urdb/). The
implementation is the only code that knows the source's URL, key, parameters or field names."""

from datetime import datetime
from typing import Protocol

from intelli_gateway.schemas.utility_rates import UtilityRate, UtilityRateSummary, UtilitySector


class UtilityRateSource(Protocol):
    async def search(
        self,
        *,
        location: str | None,
        utility: str | None,
        sector: UtilitySector,
        radius_miles: int,
        effective_at: datetime,
        limit: int,
    ) -> list[UtilityRateSummary]:
        """Rates in effect at `effective_at` near a location (a ZIP code or an address) or of one
        utility (exactly one of the two). Raises UtilityRateSourceError on failure."""
        ...

    async def get(self, label: str) -> UtilityRate | None:
        """One rate with every charge, or None when the source doesn't have it."""
        ...

    async def rates_in_effect(
        self, utility: str, sector: str | None, effective_at: datetime, limit: int
    ) -> list[UtilityRate]:
        """Every rate of a utility in effect at `effective_at`, with full detail."""
        ...

    async def aclose(self) -> None: ...
