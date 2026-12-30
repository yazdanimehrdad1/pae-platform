"""Utility rate test doubles: fictional URDB payloads (made up for tests, not real tariffs) and an
in-memory UtilityRateSource."""

from datetime import datetime
from typing import Any

from intelli_gateway.schemas.utility_rates import UtilityRate, UtilityRateSummary, UtilitySector

OLD_LABEL = "aaaaaaaaaaaaaaaaaaaaaaa1"
NEW_LABEL = "aaaaaaaaaaaaaaaaaaaaaaa2"
OTHER_LABEL = "aaaaaaaaaaaaaaaaaaaaaaa3"
UTILITY = "Fictional Power & Light"

# Weekdays: period 1 (peak) from 16:00 to 21:00 every month, period 0 otherwise. Weekends: 0.
WEEKDAY = [[1 if 16 <= hour < 21 else 0 for hour in range(24)] for _ in range(12)]
WEEKEND = [[0] * 24 for _ in range(12)]


def urdb_rate(label: str = NEW_LABEL, **fields: Any) -> dict[str, Any]:
    """A full-detail URDB rate (raw wire format)."""
    rate: dict[str, Any] = {
        "label": label,
        "uri": f"https://apps.openei.org/IURDB/rate/view/{label}",
        "revisions": [1_700_000_000, 1_760_000_000],
        "approved": True,
        "is_default": False,
        "utility": UTILITY,
        "eiaid": 99999,
        "name": "GS-TOU Medium General Service",
        "startdate": 1_767_225_600,
        "sector": "Commercial",
        "servicetype": "Bundled",
        "description": "A fictional time-of-use rate.",
        "source": "https://example.com/tariff.pdf",
        "basicinformationcomments": "Fixed charge is per day.",
        "peakkwcapacitymin": 20,
        "peakkwcapacitymax": 999,
        "energyratestructure": [
            [{"unit": "kWh", "rate": 0.10}],
            [{"unit": "kWh", "rate": 0.25, "adj": 0.01}],
        ],
        "energyweekdayschedule": WEEKDAY,
        "energyweekendschedule": WEEKEND,
        "demandrateunit": "kW",
        "demandratestructure": [[{"rate": 0}], [{"rate": 12.5}]],
        "demandweekdayschedule": WEEKDAY,
        "demandweekendschedule": WEEKEND,
        "flatdemandunit": "kW",
        "flatdemandstructure": [[{"rate": 20.0}], [{"rate": 15.0}]],
        "flatdemandmonths": [1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1],
        "fixedchargefirstmeter": 2.5,
        "fixedchargeunits": "$/day",
        "dgrules": "Net Metering",
        "country": "USA",
    }
    return rate | fields


def summary(label: str, name: str = "Rate", utility: str = UTILITY) -> UtilityRateSummary:
    return UtilityRateSummary(label=label, utility=utility, name=name, sector="Commercial")


class FakeUtilityRateSource:
    """Serves the given rates; records each call as (method, arguments)."""

    def __init__(
        self,
        rates: list[UtilityRate] | None = None,
        search_results: list[UtilityRateSummary] | None = None,
    ) -> None:
        self.rates = {rate.label: rate for rate in rates or []}
        self.search_results = search_results or []
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.closed = False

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
        self.calls.append(
            (
                "search",
                {
                    "location": location,
                    "utility": utility,
                    "sector": sector,
                    "radius_miles": radius_miles,
                    "effective_at": effective_at,
                    "limit": limit,
                },
            )
        )
        return list(self.search_results)

    async def get(self, label: str) -> UtilityRate | None:
        self.calls.append(("get", {"label": label}))
        return self.rates.get(label)

    async def rates_in_effect(
        self, utility: str, sector: str | None, effective_at: datetime, limit: int
    ) -> list[UtilityRate]:
        self.calls.append(("rates_in_effect", {"utility": utility, "sector": sector}))
        return [
            rate
            for rate in self.rates.values()
            if rate.utility == utility
            and (rate.start_date is None or rate.start_date <= effective_at)
            and (rate.end_date is None or rate.end_date > effective_at)
        ]

    async def aclose(self) -> None:
        self.closed = True
