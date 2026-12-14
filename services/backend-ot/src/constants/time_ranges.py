"""Time zone shorthands and the length of each time_range preset (helpers/common/date_time.py)."""

from datetime import timedelta

# Shorthand for zones people type by hand. Each alias resolves to an IANA *zone*, never
# to a fixed offset — so 'PDT' in January still yields -08:00, because the date decides
# the DST state. That makes the standard/daylight spelling irrelevant: PST and PDT are
# the same entry, and neither can be wrong for the date being queried.
#
# Deliberately US-only. Several abbreviations are ambiguous worldwide (CST is also China
# Standard Time, IST is India/Israel/Ireland, BST is British Summer/Bangladesh), so the
# list is limited to the fleet's own region and anything outside it must use a full IANA
# name.
TIMEZONE_ALIASES = {
    "PT": "America/Los_Angeles", "PST": "America/Los_Angeles", "PDT": "America/Los_Angeles",
    "MT": "America/Denver", "MST": "America/Denver", "MDT": "America/Denver",
    "CT": "America/Chicago", "CST": "America/Chicago", "CDT": "America/Chicago",
    "ET": "America/New_York", "EST": "America/New_York", "EDT": "America/New_York",
    "AKT": "America/Anchorage", "AKST": "America/Anchorage", "AKDT": "America/Anchorage",
    "HT": "Pacific/Honolulu", "HST": "Pacific/Honolulu",
    "Z": "UTC", "GMT": "UTC",
}  # fmt: skip

# How long each `time_range` preset (the TimeRange literal) is: '1M' is 30 days, '3M' 90.
TIME_RANGE_PRESET_DURATIONS: dict[str, timedelta] = {
    "1H": timedelta(hours=1),
    "6H": timedelta(hours=6),
    "12H": timedelta(hours=12),
    "1D": timedelta(days=1),
    "2D": timedelta(days=2),
    "3D": timedelta(days=3),
    "1W": timedelta(weeks=1),
    "1M": timedelta(days=30),
    "3M": timedelta(days=90),
}
