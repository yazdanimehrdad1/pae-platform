"""The similar-day profile (load_forecast/similar_day.py).

Invariant guarded: each slot is the mean of the same slot on the most recent past days of the
same type (weekday / weekend, in the site's timezone); only whole past days before today count;
a day under the coverage threshold is skipped; a type with no history borrows the other type.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from intelli_gateway.load_forecast.similar_day import ProfileSettings, build_profile
from intelli_gateway.schemas.load_forecast import LoadSample
from intelli_gateway.utils.time_slots import SLOT

UTC_ZONE = ZoneInfo("UTC")
# Monday 2026-06-15 00:00 UTC.
MONDAY = datetime(2026, 6, 15, tzinfo=UTC)


def samples(
    start: datetime, end: datetime, load: Callable[[datetime], float | None]
) -> list[LoadSample]:
    result: list[LoadSample] = []
    moment = start
    while moment < end:
        value = load(moment)
        if value is not None:
            result.append(
                LoadSample(interval_start=moment, interval_end=moment + SLOT, load_kw=value)
            )
        moment += SLOT
    return result


def weekday_load(moment: datetime) -> float:
    return 200.0 if moment.weekday() < 5 else 50.0


class TestBuildProfile:
    def test_weekdays_and_weekends_are_averaged_separately(self) -> None:
        history = samples(MONDAY - timedelta(days=14), MONDAY, weekday_load)
        # Forecast Mon..Sun.
        profile = build_profile(
            history, MONDAY, MONDAY + timedelta(days=7), UTC_ZONE, ProfileSettings()
        )
        assert len(profile) == 7 * 96
        by_day = {interval.interval_start.weekday(): interval.load_kw for interval in profile}
        assert by_day[0] == 200.0 and by_day[4] == 200.0
        assert by_day[5] == 50.0 and by_day[6] == 50.0

    def test_mean_of_the_last_n_days_only(self) -> None:
        # Older weekdays 100 kW, the last 2 weekdays 300 kW; average 2 weekdays.
        def load(moment: datetime) -> float:
            return 300.0 if moment >= MONDAY - timedelta(days=3) else 100.0

        history = samples(MONDAY - timedelta(days=14), MONDAY, load)
        profile = build_profile(
            history,
            MONDAY,
            MONDAY + timedelta(hours=1),
            UTC_ZONE,
            ProfileSettings(weekday_days=2),
        )
        # The last 2 weekdays before Monday are Thursday (100) and Friday (300).
        assert {interval.load_kw for interval in profile} == {200.0}
        assert {interval.days_used for interval in profile} == {2}

    def test_today_and_patchy_days_are_skipped(self) -> None:
        # Friday measured only half the day; Thursday fully. Today (Monday) is ignored.
        def load(moment: datetime) -> float | None:
            if moment.date() == (MONDAY - timedelta(days=3)).date() and moment.hour >= 12:
                return None
            return 500.0 if moment >= MONDAY else 100.0

        history = samples(MONDAY - timedelta(days=4), MONDAY + timedelta(hours=6), load)
        start = MONDAY + timedelta(hours=6)
        profile = build_profile(
            history, start, start + timedelta(hours=1), UTC_ZONE, ProfileSettings()
        )
        assert {interval.load_kw for interval in profile} == {100.0}
        assert {interval.days_used for interval in profile} == {1}  # Thursday only

    def test_a_type_without_history_borrows_the_other(self) -> None:
        # Only Tue-Fri measured; forecast Saturday.
        history = samples(MONDAY - timedelta(days=6), MONDAY - timedelta(days=2), weekday_load)
        saturday = MONDAY + timedelta(days=5)
        profile = build_profile(
            history, saturday, saturday + timedelta(hours=1), UTC_ZONE, ProfileSettings()
        )
        assert profile and {interval.load_kw for interval in profile} == {200.0}

    def test_no_history_gives_no_intervals(self) -> None:
        assert (
            build_profile([], MONDAY, MONDAY + timedelta(days=1), UTC_ZONE, ProfileSettings()) == []
        )

    def test_day_type_follows_the_site_timezone(self) -> None:
        # In Tokyo (UTC+9), Monday 00:00 local is Sunday 15:00 UTC: a weekday slot.
        tokyo = ZoneInfo("Asia/Tokyo")

        def load(moment: datetime) -> float:
            return 200.0 if moment.astimezone(tokyo).weekday() < 5 else 50.0

        start = datetime(2026, 6, 14, 15, 0, tzinfo=UTC)
        history = samples(start - timedelta(days=14), start, load)
        profile = build_profile(
            history, start, start + timedelta(hours=1), tokyo, ProfileSettings()
        )
        assert {interval.load_kw for interval in profile} == {200.0}
