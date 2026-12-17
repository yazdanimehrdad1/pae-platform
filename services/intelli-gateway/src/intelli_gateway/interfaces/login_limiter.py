"""Login attempt limits, shared by every instance of the service. Postgres in the service
(services/postgres/login_limiter.py); in memory in tests (tests/doubles/login_limiter.py). Both
pass tests/login_limiter_contract.py."""

from datetime import datetime
from typing import Protocol

from intelli_gateway.schemas.login_limits import LoginAdmission, LoginLimits


class LoginLimiter(Protocol):
    async def start(
        self, account_key: str, client_ip: str, at: datetime, limits: LoginLimits
    ) -> LoginAdmission:
        """Atomically for this account: refuse when `limits.max_per_account` attempts for
        `account_key`, or `limits.max_per_ip` from `client_ip`, fall within the window before
        `at`; otherwise record this attempt. `account_key` is a hash, never the typed email."""
        ...

    async def succeeded(self, account_key: str) -> None:
        """The attempt was a successful login: forget the account's attempts."""
        ...
