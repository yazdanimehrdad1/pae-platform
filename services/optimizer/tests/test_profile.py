"""The profile: 15-minute means, components added, gaps interpolated and counted."""

from datetime import UTC, datetime, timedelta

import pytest

from optimizer.sizing.profile import (
    build_profile,
    floor_to_slot,
    kw_factor,
    slot_means,
    sum_components,
)

T0 = datetime(2026, 5, 1, tzinfo=UTC)
SLOT = timedelta(minutes=15)


def test_floor_to_slot() -> None:
    assert floor_to_slot(T0 + timedelta(minutes=29, seconds=59)) == T0 + SLOT


def test_slot_means() -> None:
    samples = [(T0, 10.0), (T0 + timedelta(minutes=5), 20.0), (T0 + timedelta(minutes=16), 7.0)]
    assert slot_means(samples) == {T0: 15.0, T0 + SLOT: 7.0}


def test_components_add_only_where_all_have_data() -> None:
    load = {T0: 100.0, T0 + SLOT: 110.0}
    pv = {T0: -30.0}
    assert sum_components([load, pv]) == {T0: 70.0}


@pytest.mark.parametrize(("unit", "factor"), [("W", 0.001), ("kW", 1.0), (" MW ", 1000.0)])
def test_kw_factor(unit: str, factor: float) -> None:
    assert kw_factor(unit) == factor


def test_kw_factor_refuses_other_units() -> None:
    assert kw_factor("kWh") is None
    assert kw_factor(None) is None


def test_build_profile_fills_gaps_and_counts_them() -> None:
    values = {T0: 10.0, T0 + 3 * SLOT: 40.0}
    profile = build_profile(values, T0 - SLOT, T0 + 5 * SLOT)
    assert profile is not None
    assert profile.start == T0 - SLOT
    assert profile.values_kw == pytest.approx([10, 10, 20, 30, 40, 40])
    assert profile.missing_slots == 4


def test_build_profile_without_data() -> None:
    assert build_profile({}, T0, T0 + SLOT) is None
    assert build_profile({}) is None
