"""Limits on login attempts (auth/service.py checks them before a password is verified): at most
`max_per_account` attempts for one email and `max_per_ip` from one address within `window`."""

from datetime import timedelta

from pydantic import AwareDatetime, BaseModel


class LoginLimits(BaseModel):
    window: timedelta
    max_per_account: int
    max_per_ip: int


class LoginAdmission(BaseModel):
    """The answer to "may this login attempt go ahead?". When allowed, the attempt was recorded
    (a success then clears the account's attempts)."""

    allowed: bool
    # When an attempt would be allowed again (refused only).
    retry_at: AwareDatetime | None = None
