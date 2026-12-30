"""UrdbClient: utility rates from OpenEI's Utility Rate Database (https://openei.org/wiki/URDB,
API https://api.openei.org/utility_rates). The only code that knows URDB's URL, parameters,
field names and conventions; it returns the normalized models of schemas/utility_rates.py.

- Needs a free API key (`URDB_API_KEY`, from https://openei.org/services/api/signup). It travels
  in the query string, so request URLs must never be logged (httpx is held at WARNING).
- `effective_on_date` (Unix seconds) keeps only the rates in effect then.
- Searches use `detail=minimal` (no charges); a single rate and a utility's rates `detail=full`.
- Retries transport errors, 429 and 5xx (utils/http_retry.py). Every failure is raised as
  UtilityRateSourceError. URDB answers an error as JSON `{"error": ...}`, sometimes with 200.
"""

from collections.abc import Callable
from datetime import UTC, datetime

import httpx
from pydantic import SecretStr, ValidationError

from intelli_gateway.constants.utility_rates import (
    UTILITY_RATES_CHARGE_INTERVALS,
    UTILITY_RATES_ERROR_LOG_CHARS,
    UTILITY_RATES_SCHEDULE_HOURS,
    UTILITY_RATES_SCHEDULE_MONTHS,
    UTILITY_RATES_UNSUPPORTED_FIELDS,
)
from intelli_gateway.schemas.urdb.responses import UrdbRate, UrdbResponse, UrdbTier
from intelli_gateway.schemas.utility_rates import (
    DemandCharges,
    EnergyCharges,
    FixedCharge,
    FlatDemandCharges,
    RateTier,
    TouSchedule,
    UtilityRate,
    UtilityRateSummary,
    UtilitySector,
)
from intelli_gateway.utils.exceptions import UtilityRateSourceError
from intelli_gateway.utils.http_retry import http_retrying


class UrdbClient:
    def __init__(
        self,
        base_url: str,
        api_key: SecretStr,
        timeout_s: float,
        attempts: int,
        transport: httpx.AsyncBaseTransport | None = None,
        max_wait_s: float = 4.0,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(timeout_s), transport=transport)
        self._api_key = api_key
        self._attempts = attempts
        self._max_wait_s = max_wait_s
        self._clock = clock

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
        params: dict[str, str | int] = {
            "sector": sector,
            "effective_on_date": int(effective_at.timestamp()),
            "limit": limit,
            "detail": "minimal",
        }
        if location is not None:
            params |= {"address": location, "radius": radius_miles}
        if utility is not None:
            params["ratesforutility"] = utility
        return [summary_of(rate) for rate in await self._rates(params)]

    async def get(self, label: str) -> UtilityRate | None:
        rates = await self._rates({"getpage": label, "detail": "full"})
        matching = [rate for rate in rates if rate.label == label]
        return normalize(matching[0], self._clock()) if matching else None

    async def rates_in_effect(
        self, utility: str, sector: str | None, effective_at: datetime, limit: int
    ) -> list[UtilityRate]:
        params: dict[str, str | int] = {
            "ratesforutility": utility,
            "effective_on_date": int(effective_at.timestamp()),
            "limit": limit,
            "detail": "full",
        }
        if sector is not None:
            params["sector"] = sector
        fetched_at = self._clock()
        return [normalize(rate, fetched_at) for rate in await self._rates(params)]

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _rates(self, params: dict[str, str | int]) -> list[UrdbRate]:
        body = await self._get(
            {
                **params,
                "version": "latest",
                "format": "json",
                "api_key": self._api_key.get_secret_value(),
            }
        )
        try:
            response = UrdbResponse.model_validate_json(body)
        except ValidationError as error:
            raise UtilityRateSourceError("urdb returned an unexpected payload") from error
        if response.error is not None:  # URDB may answer an error with 200
            raise UtilityRateSourceError(
                f"urdb error: {str(response.error)[:UTILITY_RATES_ERROR_LOG_CHARS]}"
            )
        return response.items

    async def _get(self, query: dict[str, str | int]) -> bytes:
        try:
            async for attempt in http_retrying(
                self._attempts, self._max_wait_s, retry_rate_limited=True
            ):
                with attempt:
                    response = await self._client.get(self._url, params=query)
                    response.raise_for_status()
                    return response.content
        # `from None`: httpx's errors carry the request URL, and with it the API key.
        except httpx.HTTPStatusError as error:
            raise UtilityRateSourceError(f"urdb returned {error.response.status_code}") from None
        except httpx.HTTPError as error:
            raise UtilityRateSourceError(f"urdb unreachable ({type(error).__name__})") from None
        raise UtilityRateSourceError("urdb request failed")  # unreachable: reraise=True


def _time(seconds: int | None) -> datetime | None:
    return None if seconds is None else datetime.fromtimestamp(seconds, UTC)


def summary_of(rate: UrdbRate) -> UtilityRateSummary:
    return UtilityRateSummary(
        label=rate.label,
        utility=rate.utility,
        utility_eia_id=rate.eiaid,
        name=rate.name,
        sector=rate.sector,
        service_type=rate.servicetype,
        description=rate.description,
        start_date=_time(rate.startdate),
        end_date=_time(rate.enddate),
        is_default=rate.is_default,
        approved=rate.approved,
        peak_kw_min=rate.peakkwcapacitymin,
        peak_kw_max=rate.peakkwcapacitymax,
        voltage_category=rate.voltagecategory,
        uri=rate.uri,
    )


def _tiers(periods: list[list[UrdbTier]]) -> list[list[RateTier]]:
    return [
        [
            RateTier(
                rate=tier.rate or 0.0,
                adjustment=tier.adj or 0.0,
                max_units=tier.max,
                unit=tier.unit,
                sell=tier.sell,
            )
            for tier in period
        ]
        for period in periods
    ]


def _matrix_problem(matrix: list[list[int]], period_count: int) -> str | None:
    if len(matrix) != UTILITY_RATES_SCHEDULE_MONTHS or any(
        len(month) != UTILITY_RATES_SCHEDULE_HOURS for month in matrix
    ):
        return "is not 12 months x 24 hours"
    if any(not 0 <= index < period_count for month in matrix for index in month):
        return "names a period the rate doesn't have"
    return None


def _schedule(
    name: str,
    periods: list[list[UrdbTier]] | None,
    weekday: list[list[int]] | None,
    weekend: list[list[int]] | None,
    problems: list[str],
) -> tuple[list[list[RateTier]], TouSchedule] | None:
    """The periods and schedule of one time-of-use charge, or None when the rate has none (or
    it is malformed: then a problem is noted and the charge is left out)."""
    if not periods:
        return None
    if weekday is None or weekend is None:
        problems.append(f"{name}: periods without a schedule (left out)")
        return None
    if any(not period for period in periods):
        problems.append(f"{name}: a period has no tiers (left out)")
        return None
    for which, matrix in (("weekday", weekday), ("weekend", weekend)):
        problem = _matrix_problem(matrix, len(periods))
        if problem is not None:
            problems.append(f"{name}: the {which} schedule {problem} (left out)")
            return None
    return _tiers(periods), TouSchedule(weekday=weekday, weekend=weekend)


def _flat_demand(rate: UrdbRate, problems: list[str]) -> FlatDemandCharges | None:
    periods, months = rate.flatdemandstructure, rate.flatdemandmonths
    if not periods:
        return None
    if (
        months is None
        or len(months) != UTILITY_RATES_SCHEDULE_MONTHS
        or any(not 0 <= index < len(periods) for index in months)
        or any(not period for period in periods)
    ):
        problems.append("flat demand: the months don't match the periods (left out)")
        return None
    return FlatDemandCharges(periods=_tiers(periods), months=months, unit=rate.flatdemandunit)


def _charge(
    amount: float | None, units: str | None, name: str, problems: list[str]
) -> FixedCharge | None:
    if not amount:
        return None
    per = UTILITY_RATES_CHARGE_INTERVALS.get(units or "$/month")
    if per is None:
        problems.append(f"{name}: unknown unit {units!r} (left out)")
        return None
    return FixedCharge(amount=amount, per=per)


def _unsupported(rate: UrdbRate) -> list[str]:
    extra = rate.model_extra or {}
    return [field for field in UTILITY_RATES_UNSUPPORTED_FIELDS if _has_value(extra.get(field))]


def _has_value(value: object) -> bool:
    """A field that is set to something other than nothing or zeros."""
    if value is None or value is False or value == 0 or value == "":
        return False
    if isinstance(value, list):
        items: list[object] = value  # pyright: ignore[reportUnknownVariableType]
        return any(_has_value(item) for item in items)
    return True


def normalize(rate: UrdbRate, fetched_at: datetime) -> UtilityRate:
    problems: list[str] = []
    energy = _schedule(
        "energy",
        rate.energyratestructure,
        rate.energyweekdayschedule,
        rate.energyweekendschedule,
        problems,
    )
    demand = _schedule(
        "demand",
        rate.demandratestructure,
        rate.demandweekdayschedule,
        rate.demandweekendschedule,
        problems,
    )
    fuel = rate.fueladjustmentsmonthly
    if fuel is not None and len(fuel) != UTILITY_RATES_SCHEDULE_MONTHS:
        problems.append("energy: fuel adjustments are not 12 months (left out)")
        fuel = None
    comments = [
        text.strip()
        for text in (rate.basicinformationcomments, rate.energycomments, rate.demandcomments)
        if text and text.strip()
    ]
    return UtilityRate(
        **summary_of(rate).model_dump(),
        supersedes=rate.supersedes or rate.supercedes,
        source_url=rate.source,
        revised_at=_time(max(rate.revisions)) if rate.revisions else None,
        fetched_at=fetched_at,
        energy=(
            None
            if energy is None
            else EnergyCharges(
                periods=energy[0],
                schedule=energy[1],
                fuel_adjustments_monthly=fuel if fuel and any(fuel) else None,
            )
        ),
        demand=(
            None
            if demand is None
            else DemandCharges(
                periods=demand[0],
                schedule=demand[1],
                unit=rate.demandrateunit,
                window_minutes=rate.demandwindow,
            )
        ),
        flat_demand=_flat_demand(rate, problems),
        fixed_charge=_charge(
            rate.fixedchargefirstmeter, rate.fixedchargeunits, "fixed charge", problems
        ),
        minimum_charge=_charge(rate.mincharge, rate.minchargeunits, "minimum charge", problems),
        net_metering=rate.dgrules,
        comments=comments,
        unsupported=_unsupported(rate),
        problems=problems,
    )
