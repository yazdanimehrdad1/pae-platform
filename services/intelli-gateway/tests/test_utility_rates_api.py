"""The utility-rate endpoints and UtilityRateService, end to end over a fake rate source.

Invariant guarded: the routes need a login (401 without a session when dev headers are off);
a search takes exactly one of location or utility (422 otherwise), asks for rates in effect now
and comes back sorted; an unknown rate is 404, a malformed id 422. The status of a rate: ended
when its end date has passed, superseded by the rates in effect now that name it in
`supersedes`, `found: false` when the database no longer has it. Without an API key every route
answers 503 with the "not set up" message.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from doubles.fakes import ScriptedLLMClient, make_settings
from doubles.services import build_test_services
from doubles.utility_rates import (
    NEW_LABEL,
    OLD_LABEL,
    OTHER_LABEL,
    UTILITY,
    FakeUtilityRateSource,
    summary,
    urdb_rate,
)

from intelli_gateway.app import create_app
from intelli_gateway.schemas.urdb.responses import UrdbRate
from intelli_gateway.schemas.utility_rates import UtilityRateSearch, UtilityRateStatus
from intelli_gateway.services.urdb.client import normalize

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
BASE = "/api/v1/utility-rates"


def rate(label: str, **fields: Any) -> Any:
    return normalize(UrdbRate.model_validate(urdb_rate(label, **fields)), NOW)


def make_client(
    source: FakeUtilityRateSource | None, dev_headers: bool = True
) -> httpx.AsyncClient:
    settings = make_settings(
        ANTHROPIC_API_KEY="test-key", AUTH_DEV_HEADERS="true" if dev_headers else "false"
    )
    services = build_test_services(
        settings,
        llm=ScriptedLLMClient(),
        clock=lambda: NOW,
        utility_rate_source=source,
    )
    app = create_app(settings, services)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


class TestSearch:
    async def test_near_a_location_sorted(self) -> None:
        source = FakeUtilityRateSource(
            search_results=[
                summary(OTHER_LABEL, "B rate", "Zeta Electric"),
                summary(NEW_LABEL, "B rate"),
                summary(OLD_LABEL, "A rate"),
            ]
        )
        async with make_client(source) as client:
            response = await client.get(BASE, params={"location": " 94103 "})
        assert response.status_code == 200, response.text
        found = UtilityRateSearch.model_validate(response.json())
        assert [item.label for item in found.items] == [OLD_LABEL, NEW_LABEL, OTHER_LABEL]
        assert not found.truncated
        method, arguments = source.calls[0]
        assert method == "search"
        assert arguments["location"] == "94103" and arguments["utility"] is None
        assert arguments["effective_at"] == NOW and arguments["sector"] == "Commercial"

    async def test_needs_exactly_one_of_location_and_utility(self) -> None:
        async with make_client(FakeUtilityRateSource()) as client:
            neither = await client.get(BASE)
            both = await client.get(BASE, params={"location": "94103", "utility": UTILITY})
        assert neither.status_code == 422 and both.status_code == 422

    async def test_radius_is_bounded(self) -> None:
        async with make_client(FakeUtilityRateSource()) as client:
            response = await client.get(BASE, params={"location": "94103", "radius_miles": 500})
        assert response.status_code == 422


class TestGet:
    async def test_one_rate(self) -> None:
        source = FakeUtilityRateSource([rate(NEW_LABEL)])
        async with make_client(source) as client:
            response = await client.get(f"{BASE}/{NEW_LABEL}")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["label"] == NEW_LABEL and body["energy"]["periods"][1][0]["rate"] == 0.25

    async def test_unknown_is_404(self) -> None:
        async with make_client(FakeUtilityRateSource()) as client:
            response = await client.get(f"{BASE}/{NEW_LABEL}")
        assert response.status_code == 404

    async def test_malformed_label_is_422(self) -> None:
        async with make_client(FakeUtilityRateSource()) as client:
            response = await client.get(f"{BASE}/not-an-id!")
        assert response.status_code == 422


class TestStatus:
    async def status(self, source: FakeUtilityRateSource, label: str) -> UtilityRateStatus:
        async with make_client(source) as client:
            response = await client.get(f"{BASE}/{label}/status")
        assert response.status_code == 200, response.text
        return UtilityRateStatus.model_validate(response.json())

    async def test_ended_and_superseded(self) -> None:
        ended = int((NOW - timedelta(days=30)).timestamp())
        source = FakeUtilityRateSource(
            [
                rate(OLD_LABEL, enddate=ended),
                rate(NEW_LABEL, supersedes=OLD_LABEL),
                rate(OTHER_LABEL),
            ]
        )
        status = await self.status(source, OLD_LABEL)
        assert status.found and status.ended
        assert [successor.label for successor in status.superseded_by] == [NEW_LABEL]
        assert ("rates_in_effect", {"utility": UTILITY, "sector": "Commercial"}) in source.calls

    async def test_current(self) -> None:
        status = await self.status(FakeUtilityRateSource([rate(NEW_LABEL)]), NEW_LABEL)
        assert status.found and not status.ended and status.superseded_by == []
        assert status.revised_at is not None

    async def test_withdrawn(self) -> None:
        status = await self.status(FakeUtilityRateSource(), NEW_LABEL)
        assert not status.found and not status.ended


class TestAccess:
    async def test_needs_a_login(self) -> None:
        async with make_client(FakeUtilityRateSource(), dev_headers=False) as client:
            response = await client.get(BASE, params={"location": "94103"})
        assert response.status_code == 401

    async def test_not_set_up_without_a_key(self) -> None:
        async with make_client(None) as client:
            response = await client.get(BASE, params={"location": "94103"})
        assert response.status_code == 503
        assert response.json()["detail"] == (
            "This feature is not set up on this server. Ask your administrator."
        )

    async def test_an_empty_key_is_not_set_up(self) -> None:
        settings = make_settings(ANTHROPIC_API_KEY="test-key", URDB_API_KEY=" ")
        assert settings.urdb_api_key is None
