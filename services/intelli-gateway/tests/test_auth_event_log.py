"""The in-memory auth event log passes the shared contract (the Postgres one runs the same checks
in tests/integration/test_postgres_auth_event_log.py)."""

from collections.abc import Awaitable, Callable

import pytest
from auth_event_log_contract import CHECKS
from doubles.auth_event_log import InMemoryAuthEventLog

from intelli_gateway.interfaces.auth_event_log import AuthEventLog


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_in_memory_auth_event_log(check: Callable[[AuthEventLog], Awaitable[None]]) -> None:
    await check(InMemoryAuthEventLog())
