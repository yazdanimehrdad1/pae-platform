"""Per-user limits on asking the AI (agent/service.py checks them before Claude is called): at
most `quota_per_hour` asks in any rolling hour, and one ask running at a time."""

from datetime import datetime, timedelta
from typing import Literal

from pydantic import AwareDatetime, BaseModel

ASK_QUOTA_WINDOW = timedelta(hours=1)

AskRefusal = Literal["quota", "busy"]


class AskLimits(BaseModel):
    # Asks in any rolling hour; 0 = no hourly limit (one at a time still applies).
    quota_per_hour: int
    # How long a running ask holds its lease: longer than an ask can run, so a lease left by a
    # crashed instance frees itself.
    lease: timedelta


class AskAdmission(BaseModel):
    """The answer to "may this user start an ask now?". When allowed, the ask was counted and
    holds the lease `lease_token` until it finishes."""

    allowed: bool
    refusal: AskRefusal | None = None
    # When an ask would be allowed again (quota), or when the running ask's lease ends (busy).
    retry_at: AwareDatetime | None = None
    lease_token: str | None = None


def retry_after_seconds(admission: AskAdmission, now: datetime) -> int | None:
    """Whole seconds until `retry_at` (at least 1), for the Retry-After header."""
    if admission.retry_at is None:
        return None
    return max(1, int((admission.retry_at - now).total_seconds() + 0.999))
