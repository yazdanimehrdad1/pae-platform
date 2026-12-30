"""UtilityRateService: what the utility-rates routes call. It reads the rate source on every
request (no cache yet) and keeps nothing.

The currency check (`status`) works from two facts the rate database keeps:
- a rate's `end_date`, set when the utility retired it: past it, the rate has **ended**
- a newer rate names the one it replaced in `supersedes`, so the rates in effect now that name
  this one **supersede** it. The database has no "replaced by" field, so this reads every rate
  of the utility in effect now (one request). Its editors don't always fill `supersedes`: a rate
  may end with no successor found.
"""

from collections.abc import Callable
from datetime import UTC, datetime

from intelli_gateway.constants.utility_rates import UTILITY_RATES_PAGE_LIMIT
from intelli_gateway.interfaces.utility_rate_source import UtilityRateSource
from intelli_gateway.schemas.utility_rates import (
    UtilityRate,
    UtilityRateSearch,
    UtilityRateStatus,
    UtilityRateSummary,
    UtilitySector,
)
from intelli_gateway.utils.exceptions import (
    ConfigurationError,
    InvalidRequestError,
    NotFoundError,
)


class UtilityRateService:
    """`source` is None when no rate database is set up (no API key): every call then raises
    ConfigurationError (503 "not set up")."""

    def __init__(
        self,
        source: UtilityRateSource | None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        page_limit: int = UTILITY_RATES_PAGE_LIMIT,
    ) -> None:
        self._source_or_none = source
        self._clock = clock
        self._page_limit = page_limit

    async def search(
        self,
        *,
        location: str | None,
        utility: str | None,
        sector: UtilitySector,
        radius_miles: int,
    ) -> UtilityRateSearch:
        """The rates in effect now near a location or of one utility, by utility then name."""
        location = (location or "").strip() or None
        utility = (utility or "").strip() or None
        if (location is None) == (utility is None):
            raise InvalidRequestError("give either a location (ZIP code or address) or a utility")
        items = await self._source.search(
            location=location,
            utility=utility,
            sector=sector,
            radius_miles=radius_miles,
            effective_at=self._clock(),
            limit=self._page_limit,
        )
        items.sort(key=lambda rate: (rate.utility, rate.name, rate.label))
        return UtilityRateSearch(items=items, truncated=len(items) >= self._page_limit)

    async def get(self, label: str) -> UtilityRate:
        rate = await self._source.get(label)
        if rate is None:
            raise NotFoundError(f"utility rate {label} not found")
        return rate

    async def status(self, label: str) -> UtilityRateStatus:
        now = self._clock()
        rate = await self._source.get(label)
        if rate is None:
            return UtilityRateStatus(label=label, checked_at=now, found=False, ended=False)
        successors = await self._source.rates_in_effect(
            rate.utility, rate.sector, now, self._page_limit
        )
        superseded_by = [
            UtilityRateSummary.model_validate(successor.model_dump())
            for successor in successors
            if successor.supersedes == label and successor.label != label
        ]
        return UtilityRateStatus(
            label=label,
            checked_at=now,
            found=True,
            ended=rate.end_date is not None and rate.end_date <= now,
            end_date=rate.end_date,
            revised_at=rate.revised_at,
            superseded_by=superseded_by,
        )

    @property
    def _source(self) -> UtilityRateSource:
        if self._source_or_none is None:
            raise ConfigurationError("utility rates: URDB_API_KEY is not set")
        return self._source_or_none

    async def aclose(self) -> None:
        if self._source_or_none is not None:
            await self._source_or_none.aclose()
