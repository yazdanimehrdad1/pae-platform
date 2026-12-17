"""The in-memory LoginLimiter passes the shared limiter contract (the Postgres one runs the same
checks in tests/integration/test_postgres_login_limiter.py).

Invariant guarded: within the window, at most max_per_account attempts per account and
max_per_ip per client address go ahead; refused attempts cost nothing; a success clears only its
own account.
"""

from collections.abc import Awaitable, Callable

import pytest
from doubles.login_limiter import InMemoryLoginLimiter
from login_limiter_contract import CHECKS

from intelli_gateway.interfaces.login_limiter import LoginLimiter


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.__name__)
async def test_in_memory_login_limiter(check: Callable[[LoginLimiter], Awaitable[None]]) -> None:
    await check(InMemoryLoginLimiter())
