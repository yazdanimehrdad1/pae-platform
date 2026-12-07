"""The request id a response carries.

Invariant guarded: a caller's X-Request-Id is kept only if it is 1-64 letters, digits or '-';
anything else (too long, spaces, newlines, other characters) is replaced by a generated id, so a
caller can't put arbitrary text into the logs, the response header or an error body.
"""

import re

import httpx
import pytest
from doubles.fakes import ScriptedLLMClient, fixed_clock
from doubles.services import build_test_services

from intelli_gateway.api.middleware.request_id import resolve_request_id
from intelli_gateway.app import create_app
from intelli_gateway.config import Settings

GENERATED_ID = re.compile(r"[0-9a-f]{32}")


@pytest.mark.parametrize(
    "incoming",
    ["req-123", "a", "A" * 64, "0f8e-4c1a-9b2d"],
    ids=["plain", "one", "max", "uuid-ish"],
)
def test_a_valid_id_is_kept(incoming: str) -> None:
    assert resolve_request_id(incoming) == incoming


@pytest.mark.parametrize(
    "incoming",
    [None, "", "A" * 65, "has space", "line\nbreak", "semi;colon", "under_score", "café"],
    ids=["missing", "empty", "too-long", "space", "newline", "semicolon", "underscore", "unicode"],
)
def test_an_invalid_id_is_replaced(incoming: str | None) -> None:
    assert GENERATED_ID.fullmatch(resolve_request_id(incoming))


async def test_the_response_header_carries_the_resolved_id(settings: Settings) -> None:
    app = create_app(
        settings, build_test_services(settings, llm=ScriptedLLMClient(), clock=fixed_clock)
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        kept = await client.get("/healthz", headers={"X-Request-Id": "req-123"})
        replaced = await client.get("/healthz", headers={"X-Request-Id": "x" * 200})

    assert kept.headers["X-Request-Id"] == "req-123"
    assert GENERATED_ID.fullmatch(replaced.headers["X-Request-Id"])
