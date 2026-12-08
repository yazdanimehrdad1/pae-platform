"""Time helpers shared by the forecasts and the agent: 15-minute slots aligned to the UTC clock,
and a site's time zone by name."""

import math
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
SLOT = timedelta(minutes=15)


def floor_to_step(moment: datetime, step: timedelta) -> datetime:
    """`moment` rounded down to a whole multiple of `step` since the epoch, in UTC."""
    return EPOCH + math.floor((moment - EPOCH) / step) * step


def floor_to_slot(moment: datetime) -> datetime:
    """The start of the 15-minute slot holding `moment`, in UTC."""
    return floor_to_step(moment, SLOT)


def zone_info_or_none(name: str) -> ZoneInfo | None:
    """The IANA time zone called `name`, or None when it is unknown or not a valid key."""
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None
