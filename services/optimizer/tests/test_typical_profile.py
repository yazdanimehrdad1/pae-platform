"""Typical load profiles: a full year in the study's time zone, scaled exactly to min and max,
shaped by day type and season, and the same on every run."""

from datetime import UTC, datetime, timedelta
from typing import get_args

from optimizer.constants.typical_profiles import (
    TYPICAL_LOAD_LABELS,
    TYPICAL_PROFILE_SEASON,
    TYPICAL_PROFILE_WEEKDAY,
    TYPICAL_PROFILE_WEEKEND,
    TypicalLoadType,
)
from optimizer.sizing.typical_profile import typical_profile

SLOTS_PER_DAY = 96


def test_every_load_type_has_a_full_shape() -> None:
    for load_type in get_args(TypicalLoadType):
        assert len(TYPICAL_PROFILE_WEEKDAY[load_type]) == 24
        assert len(TYPICAL_PROFILE_WEEKEND[load_type]) == 24
        assert len(TYPICAL_PROFILE_SEASON[load_type]) == 12
        assert TYPICAL_LOAD_LABELS[load_type]


def test_a_year_in_the_zone_scaled_to_min_and_max() -> None:
    profile = typical_profile("office", 50, 300, 2025, "America/Los_Angeles")
    assert profile.start == datetime(2025, 1, 1, 8, tzinfo=UTC)
    assert len(profile.values_kw) == 365 * SLOTS_PER_DAY
    assert min(profile.values_kw) == 50
    assert max(profile.values_kw) == 300
    assert profile.missing_slots == 0


def test_a_leap_year_has_one_more_day() -> None:
    assert len(typical_profile("school", 0, 10, 2024, "UTC").values_kw) == 366 * SLOTS_PER_DAY


def test_the_same_inputs_give_the_same_profile() -> None:
    first = typical_profile("ev_charging", 0, 150, 2025, "UTC")
    second = typical_profile("ev_charging", 0, 150, 2025, "UTC")
    other_year = typical_profile("ev_charging", 0, 150, 2026, "UTC")
    assert first.values_kw == second.values_kw
    assert first.values_kw != other_year.values_kw


def _mean_at(values: list[float], start: datetime, day: datetime, hour: int) -> float:
    index = int((day + timedelta(hours=hour) - start) / timedelta(minutes=15))
    return sum(values[index : index + 4]) / 4


def test_office_is_busy_on_weekday_afternoons_and_in_summer() -> None:
    profile = typical_profile("office", 0, 100, 2025, "UTC")
    values, start = profile.values_kw, profile.start
    monday_jan = datetime(2025, 1, 6, tzinfo=UTC)
    saturday_jan = datetime(2025, 1, 4, tzinfo=UTC)
    monday_jul = datetime(2025, 7, 7, tzinfo=UTC)
    assert _mean_at(values, start, monday_jan, 14) > 2 * _mean_at(values, start, monday_jan, 3)
    assert _mean_at(values, start, monday_jan, 14) > 2 * _mean_at(values, start, saturday_jan, 14)
    assert _mean_at(values, start, monday_jul, 14) > _mean_at(values, start, monday_jan, 14)


def test_a_three_shift_factory_runs_through_the_night() -> None:
    profile = typical_profile("factory_3_shift", 0, 100, 2025, "UTC")
    monday = datetime(2025, 3, 3, tzinfo=UTC)
    night = _mean_at(profile.values_kw, profile.start, monday, 2)
    afternoon = _mean_at(profile.values_kw, profile.start, monday, 15)
    one_shift = typical_profile("factory_1_shift", 0, 100, 2025, "UTC")
    one_shift_night = _mean_at(one_shift.values_kw, one_shift.start, monday, 2)
    assert night > 0.8 * afternoon
    assert night > 3 * one_shift_night
