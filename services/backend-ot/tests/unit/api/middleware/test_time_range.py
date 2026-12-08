"""Unit tests for the global start_time/end_time check (api.middleware.time_range).

Invariants guarded: a request whose start_time or end_time is not ISO 8601 is a 400 before it
reaches any endpoint; a reversed range (start after end) is a 400; a valid range, a request
with only one bound or none, and a mixed pair (one bound with an offset, one without, which
the endpoint reconciles) all pass through untouched.
"""

import httpx
from fastapi import FastAPI

from api.middleware.time_range import validate_time_range
from schemas.tests_models import ApiErrorResponse


class EndpointCalls:
    def __init__(self) -> None:
        self.count = 0


def build_app(endpoint_calls: EndpointCalls) -> FastAPI:
    app = FastAPI()
    app.middleware("http")(validate_time_range)

    @app.get("/readings")
    async def readings() -> dict[str, str]:
        endpoint_calls.count += 1
        return {"status": "reached"}

    return app


async def get_readings(params: dict[str, str]) -> tuple[httpx.Response, EndpointCalls]:
    endpoint_calls = EndpointCalls()
    transport = httpx.ASGITransport(app=build_app(endpoint_calls))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/readings", params=params)
    return response, endpoint_calls


class TestPassesThrough:
    async def test_a_valid_range_reaches_the_endpoint(self):
        response, endpoint_calls = await get_readings(
            {"start_time": "2025-01-18T08:00:00Z", "end_time": "2025-01-18T09:00:00Z"}
        )
        assert response.status_code == 200
        assert endpoint_calls.count == 1

    async def test_equal_bounds_are_allowed(self):
        response, _ = await get_readings({"start_time": "2025-01-18T08:00:00Z", "end_time": "2025-01-18T08:00:00Z"})
        assert response.status_code == 200

    async def test_no_bounds_or_one_bound_is_left_to_the_endpoint(self):
        for params in ({}, {"start_time": "not-a-date"}, {"end_time": "not-a-date"}):
            response, endpoint_calls = await get_readings(params)
            assert response.status_code == 200, params
            assert endpoint_calls.count == 1

    async def test_a_mixed_pair_is_not_order_checked(self):
        # Naive start after an offset end would raise TypeError if compared; the endpoint handles it.
        response, endpoint_calls = await get_readings(
            {"start_time": "2025-01-18T10:00:00", "end_time": "2025-01-18T08:00:00Z"}
        )
        assert response.status_code == 200
        assert endpoint_calls.count == 1


class TestRejects:
    async def test_an_unparseable_bound_is_400(self):
        for params in (
            {"start_time": "yesterday", "end_time": "2025-01-18T09:00:00Z"},
            {"start_time": "2025-01-18T08:00:00Z", "end_time": "2025-13-40"},
        ):
            response, endpoint_calls = await get_readings(params)
            assert response.status_code == 400, params
            body = ApiErrorResponse.model_validate(response.json())
            assert isinstance(body.detail, str) and body.detail.startswith("Invalid time format")
            assert endpoint_calls.count == 0

    async def test_a_reversed_range_is_400(self):
        response, endpoint_calls = await get_readings(
            {"start_time": "2025-01-18T09:00:00Z", "end_time": "2025-01-18T08:00:00Z"}
        )
        assert response.status_code == 400
        body = ApiErrorResponse.model_validate(response.json())
        assert body.detail == "start_time must be less than or equal to end_time"
        assert endpoint_calls.count == 0

    async def test_a_reversed_naive_range_is_400(self):
        response, _ = await get_readings({"start_time": "2025-01-18T09:00:00", "end_time": "2025-01-18T08:00:00"})
        assert response.status_code == 400
