"""The in-memory AskLimiter passes the shared limiter contract (the Postgres one runs the same
checks in tests/integration/test_postgres_ask_limiter.py).

Invariant guarded: a user starts at most quota_per_hour asks in any rolling hour (0 = no limit)
and runs one at a time; refusals cost nothing; an abandoned lease frees itself; users don't
affect each other.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

import pytest
from ask_limiter_contract import CHECKS
from doubles.ask_limiter import InMemoryAskLimiter

from intelli_gateway.interfaces.ask_limiter import AskLimiter
from intelli_gateway.schemas.ask_limits import AskAdmission, retry_after_seconds


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_in_memory_ask_limiter(check: Callable[[AskLimiter], Awaitable[None]]) -> None:
    await check(InMemoryAskLimiter())


class TestRetryAfterSeconds:
    NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)

    def test_rounds_up_to_whole_seconds(self) -> None:
        admission = AskAdmission(
            allowed=False, refusal="quota", retry_at=datetime(2026, 6, 15, 12, 0, 1, 200_000, UTC)
        )
        assert retry_after_seconds(admission, self.NOW) == 2

    def test_at_least_one_second(self) -> None:
        admission = AskAdmission(allowed=False, refusal="busy", retry_at=self.NOW)
        assert retry_after_seconds(admission, self.NOW) == 1

    def test_none_without_a_retry_time(self) -> None:
        assert retry_after_seconds(AskAdmission(allowed=True), self.NOW) is None
