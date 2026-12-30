"""Typical PV: the sun's position and clear-sky output are right, a year's yield follows the
climate, and the same inputs give the same profile."""

import math
from datetime import UTC, datetime, timedelta

import pytest

from optimizer.constants.typical_pv import TypicalPvClimate
from optimizer.sizing.typical_pv import (
    clear_sky_output,
    default_azimuth,
    default_tilt,
    sun_position,
    typical_pv,
    zone_gap_hours,
    zone_mismatch,
)

SLOTS_PER_DAY = 96
NEW_YEAR = datetime(2025, 1, 1, tzinfo=UTC)


def test_the_sun_is_due_south_and_high_at_solar_noon_on_the_june_solstice() -> None:
    # Greenwich, 21 June 2025, 12:02 UTC (solar noon, equation of time ~ -2 min).
    cos_zenith, azimuth = sun_position(datetime(2025, 6, 21, 12, 2, tzinfo=UTC), 51.48, 0.0)
    assert cos_zenith == pytest.approx(math.cos(math.radians(51.48 - 23.44)), abs=0.005)
    assert azimuth == pytest.approx(180, abs=2)


def test_no_output_at_night() -> None:
    cos_zenith, azimuth = sun_position(datetime(2025, 6, 21, 0, 0, tzinfo=UTC), 51.48, 0.0)
    assert cos_zenith < 0
    assert clear_sky_output(cos_zenith, azimuth, 35, 180) == 0


def test_default_panels_face_the_equator_at_the_latitude_up_to_35_degrees() -> None:
    assert (default_tilt(20), default_azimuth(20)) == (20, 180)
    assert (default_tilt(-33.9), default_azimuth(-33.9)) == (33.9, 0)
    assert default_tilt(60) == 35


def test_a_year_never_exceeds_capacity_and_follows_the_climate() -> None:
    def yearly_kwh_per_kwp(climate: TypicalPvClimate) -> float:
        profile = typical_pv(NEW_YEAR, 365 * SLOTS_PER_DAY, 100, 37.4, -122.0, climate)
        assert len(profile.values_kw) == 365 * SLOTS_PER_DAY
        assert profile.missing_slots == 0
        assert 0 <= min(profile.values_kw) and max(profile.values_kw) <= 100
        return sum(profile.values_kw) / 4 / 100

    sunny, average, cloudy = (yearly_kwh_per_kwp(c) for c in ("sunny", "average", "cloudy"))
    assert sunny > average > cloudy
    assert 1300 < average < 1800


def test_the_southern_hemisphere_makes_more_in_december() -> None:
    profile = typical_pv(NEW_YEAR, 365 * SLOTS_PER_DAY, 100, -33.9, 151.2, "sunny")
    january = sum(profile.values_kw[: 31 * SLOTS_PER_DAY])
    june = sum(profile.values_kw[151 * SLOTS_PER_DAY : 181 * SLOTS_PER_DAY])
    assert january > june


def test_the_same_inputs_give_the_same_profile_on_any_window() -> None:
    whole = typical_pv(NEW_YEAR, 30 * SLOTS_PER_DAY, 50, 40, -105, "average")
    assert typical_pv(NEW_YEAR, 30 * SLOTS_PER_DAY, 50, 40, -105, "average") == whole
    # A later window gets the same weather for the same slots.
    later = typical_pv(
        NEW_YEAR + timedelta(days=10, hours=3), 5 * SLOTS_PER_DAY, 50, 40, -105, "average"
    )
    first = 10 * SLOTS_PER_DAY + 12
    assert later.values_kw == whole.values_kw[first : first + 5 * SLOTS_PER_DAY]


def test_a_longitude_that_does_not_fit_the_time_zone_is_flagged() -> None:
    assert zone_gap_hours(-122.08, "America/Los_Angeles") == pytest.approx(0.14, abs=0.01)
    assert zone_mismatch(-122.08, "America/Los_Angeles") is None
    assert zone_mismatch(151.2, "Australia/Sydney") is None
    assert zone_mismatch(-171.8, "Pacific/Apia") is None  # +13 wraps to -11
    sign_typo = zone_mismatch(122.08, "America/Los_Angeles")
    assert sign_typo is not None and "west is negative" in sign_typo
    wrong_zone = zone_mismatch(-122.08, "UTC")
    assert wrong_zone is not None and "8 hours" in wrong_zone
    assert "Unknown time zone" in (zone_mismatch(0, "Mars/Olympus") or "")
