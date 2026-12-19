"""UrdbClient: URDB's wire format in, normalized utility rates out.

Invariant guarded: every request carries version/format/api_key; searches ask for rates in
effect at the given time (Unix seconds) with minimal detail, near a location (address + radius)
or of one utility; one rate and a utility's rates ask for full detail. Periods/tiers/schedules
map 1:1, `adj` is kept apart from `rate`, the fixed charge's unit maps to day/month/year, the
latest revision becomes `revised_at`, `supersedes` is read under both spellings. A malformed
schedule drops only that charge (noted in `problems`); charges the model doesn't carry are listed
in `unsupported`. Errors (4xx, 5xx after retries, an error body with 200, a bad payload) raise
UtilityRateSourceError; 5xx and 429 are retried, other 4xx are not.
"""

import json
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from doubles.utility_rates import NEW_LABEL, OLD_LABEL, UTILITY, WEEKDAY, urdb_rate
from pydantic import SecretStr

from intelli_gateway.services.urdb.client import UrdbClient
from intelli_gateway.utils.exceptions import UtilityRateSourceError

URL = "https://urdb.test/utility_rates"
NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def make_client(handler: Any, attempts: int = 2) -> tuple[UrdbClient, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        result: httpx.Response = handler(request)
        return result

    client = UrdbClient(
        base_url=URL,
        api_key=SecretStr("test-key"),
        timeout_s=5,
        attempts=attempts,
        transport=httpx.MockTransport(handle),
        max_wait_s=0,
        clock=lambda: NOW,
    )
    return client, seen


def items(*rates: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json={"items": list(rates)})


class TestRequests:
    async def test_search_near_a_location(self) -> None:
        client, seen = make_client(lambda _request: items(urdb_rate()))
        found = await client.search(
            location="94103",
            utility=None,
            sector="Commercial",
            radius_miles=10,
            effective_at=NOW,
            limit=500,
        )
        params = seen[0].url.params
        assert params["address"] == "94103" and params["radius"] == "10"
        assert params["effective_on_date"] == str(int(NOW.timestamp()))
        assert params["detail"] == "minimal" and params["sector"] == "Commercial"
        assert (params["version"], params["format"], params["api_key"]) == (
            "latest",
            "json",
            "test-key",
        )
        assert "ratesforutility" not in params
        assert [rate.label for rate in found] == [NEW_LABEL]

    async def test_search_one_utility(self) -> None:
        client, seen = make_client(lambda _request: items())
        await client.search(
            location=None,
            utility=UTILITY,
            sector="Industrial",
            radius_miles=10,
            effective_at=NOW,
            limit=500,
        )
        params = seen[0].url.params
        assert params["ratesforutility"] == UTILITY and "address" not in params

    async def test_get_asks_for_full_detail(self) -> None:
        client, seen = make_client(lambda _request: items(urdb_rate()))
        rate = await client.get(NEW_LABEL)
        assert seen[0].url.params["getpage"] == NEW_LABEL
        assert seen[0].url.params["detail"] == "full"
        assert rate is not None and rate.fetched_at == NOW

    async def test_get_unknown_is_none(self) -> None:
        client, _ = make_client(lambda _request: items())
        assert await client.get(NEW_LABEL) is None

    async def test_rates_in_effect(self) -> None:
        client, seen = make_client(lambda _request: items(urdb_rate(), urdb_rate(OLD_LABEL)))
        rates = await client.rates_in_effect(UTILITY, "Commercial", NOW, 500)
        params = seen[0].url.params
        assert params["ratesforutility"] == UTILITY and params["detail"] == "full"
        assert params["effective_on_date"] == str(int(NOW.timestamp()))
        assert [rate.label for rate in rates] == [NEW_LABEL, OLD_LABEL]


class TestNormalize:
    async def get(self, **fields: Any) -> Any:
        client, _ = make_client(lambda _request: items(urdb_rate(**fields)))
        return await client.get(NEW_LABEL)

    async def test_charges(self) -> None:
        rate = await self.get()
        assert rate.energy is not None
        peak = rate.energy.periods[1][0]
        assert (peak.rate, peak.adjustment, peak.unit) == (0.25, 0.01, "kWh")
        assert rate.energy.schedule.weekday == WEEKDAY
        assert rate.demand is not None and rate.demand.periods[1][0].rate == 12.5
        assert rate.demand.unit == "kW"
        assert rate.flat_demand is not None and rate.flat_demand.months[4] == 0
        assert rate.fixed_charge is not None
        assert (rate.fixed_charge.amount, rate.fixed_charge.per) == (2.5, "day")
        assert rate.net_metering == "Net Metering"
        assert rate.comments == ["Fixed charge is per day."]
        assert rate.unsupported == [] and rate.problems == []

    async def test_dates_and_revision(self) -> None:
        rate = await self.get(enddate=1_780_000_000)
        assert rate.start_date == datetime.fromtimestamp(1_767_225_600, UTC)
        assert rate.end_date == datetime.fromtimestamp(1_780_000_000, UTC)
        assert rate.revised_at == datetime.fromtimestamp(1_760_000_000, UTC)

    @pytest.mark.parametrize("field", ["supersedes", "supercedes"])
    async def test_supersedes_both_spellings(self, field: str) -> None:
        rate = await self.get(**{field: OLD_LABEL})
        assert rate.supersedes == OLD_LABEL

    async def test_bad_schedule_drops_only_that_charge(self) -> None:
        rate = await self.get(demandweekdayschedule=[[0] * 24] * 11)
        assert rate.demand is None and rate.energy is not None
        assert rate.problems == [
            "demand: the weekday schedule is not 12 months x 24 hours (left out)"
        ]

    async def test_schedule_naming_a_missing_period(self) -> None:
        rate = await self.get(energyweekendschedule=[[2] * 24] * 12)
        assert rate.energy is None
        assert "names a period the rate doesn't have" in rate.problems[0]

    async def test_unsupported_charges_are_listed(self) -> None:
        rate = await self.get(
            demandratchetpercentage=[0.5] * 12,
            coincidentratestructure=[[{"rate": 3}]],
            lookbackMonths=[False] * 12,  # all off: not a charge
        )
        assert rate.unsupported == ["coincidentratestructure", "demandratchetpercentage"]

    async def test_no_fixed_charge_when_zero(self) -> None:
        rate = await self.get(fixedchargefirstmeter=0)
        assert rate.fixed_charge is None


class TestErrors:
    async def test_error_body_with_200(self) -> None:
        client, _ = make_client(
            lambda _request: httpx.Response(200, json={"error": {"message": "bad parameter"}})
        )
        with pytest.raises(UtilityRateSourceError):
            await client.get(NEW_LABEL)

    async def test_bad_key_is_not_retried(self) -> None:
        client, seen = make_client(lambda _request: httpx.Response(403, json={}), attempts=3)
        with pytest.raises(UtilityRateSourceError, match="403"):
            await client.get(NEW_LABEL)
        assert len(seen) == 1

    async def test_server_error_is_retried(self) -> None:
        responses = [httpx.Response(503), items(urdb_rate())]
        client, seen = make_client(lambda _request: responses.pop(0), attempts=2)
        assert await client.get(NEW_LABEL) is not None
        assert len(seen) == 2

    async def test_unexpected_payload(self) -> None:
        client, _ = make_client(lambda _request: httpx.Response(200, content=b"not json"))
        with pytest.raises(UtilityRateSourceError):
            await client.get(NEW_LABEL)

    async def test_key_is_not_in_the_error(self) -> None:
        client, _ = make_client(lambda _request: httpx.Response(500), attempts=1)
        with pytest.raises(UtilityRateSourceError) as raised:
            await client.get(NEW_LABEL)
        assert "test-key" not in str(raised.value)
        assert raised.value.__cause__ is None and raised.value.__suppress_context__
        assert raised.value.public_message is not None
        assert "test-key" not in json.dumps(raised.value.public_message)
