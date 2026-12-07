"""What a client sees when a request fails.

Invariant guarded: an error about a system this service depends on (503) shows only its public
message, never its detail (backend-ot paths, status codes, setting names), which is logged
instead; a 4xx error shows its own message, written for the user; a bug answers a JSON 500
without its text; every error body carries the request id the X-Request-Id header has.
"""

import httpx
import pytest
from doubles.fakes import ScriptedLLMClient, fixed_clock
from doubles.services import build_test_services
from fastapi import FastAPI

from intelli_gateway.app import create_app
from intelli_gateway.config import Settings
from intelli_gateway.schemas.api_models.responses import ErrorResponse
from intelli_gateway.utils.exceptions import (
    BackendOtError,
    ConfigurationError,
    LLMUnavailableError,
    NotFoundError,
    ProviderError,
)

REQUEST_ID = "req-123"


def app_raising(settings: Settings, error: Exception) -> FastAPI:
    app = create_app(
        settings, build_test_services(settings, llm=ScriptedLLMClient(), clock=fixed_clock)
    )

    async def fail() -> None:
        raise error

    app.add_api_route("/api/test/fail", fail)
    return app


async def get_failure(settings: Settings, error: Exception) -> httpx.Response:
    transport = httpx.ASGITransport(app=app_raising(settings, error), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get("/api/test/fail", headers={"X-Request-Id": REQUEST_ID})


@pytest.mark.parametrize(
    ("error", "status", "shown"),
    [
        (
            BackendOtError("backend-ot returned 500 for /api/sites/3/devices"),
            503,
            "Site data is unavailable right now. Try again in a few minutes.",
        ),
        (
            ProviderError("open_meteo returned 400: Parameter 'tilt' must be between 0 and 90"),
            503,
            "The weather forecast is unavailable right now. Try again later.",
        ),
        (
            LLMUnavailableError("Claude API error (400)"),
            503,
            "The AI is unavailable right now. Try again later.",
        ),
        (
            LLMUnavailableError(
                "Claude credentials are not configured (set ANTHROPIC_API_KEY)",
                public_message="The AI is not set up on this server. Ask your administrator.",
            ),
            503,
            "The AI is not set up on this server. Ask your administrator.",
        ),
        (
            ConfigurationError("unknown forecast source 'x'; known: open_meteo"),
            503,
            "This feature is not set up on this server. Ask your administrator.",
        ),
        (NotFoundError("site not found"), 404, "site not found"),
    ],
    ids=lambda value: type(value).__name__ if isinstance(value, Exception) else str(value),
)
async def test_a_client_sees_the_public_message(
    settings: Settings, error: Exception, status: int, shown: str
) -> None:
    response = await get_failure(settings, error)
    assert response.status_code == status
    assert ErrorResponse.model_validate(response.json()) == ErrorResponse(
        detail=shown, request_id=REQUEST_ID
    )
    assert response.headers["X-Request-Id"] == REQUEST_ID


async def test_a_bug_answers_a_json_500_without_its_text(settings: Settings) -> None:
    response = await get_failure(settings, RuntimeError("secret internal state"))
    assert response.status_code == 500
    assert ErrorResponse.model_validate(response.json()) == ErrorResponse(
        detail="Something went wrong on our side.", request_id=REQUEST_ID
    )
    assert response.headers["X-Request-Id"] == REQUEST_ID
