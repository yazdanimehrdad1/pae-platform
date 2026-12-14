"""Unit tests for helpers.sampling.policy.

Invariant guarded: a chart gets every reading for any window up to 24 hours (exactly 24 hours
included) and plot values only for a longer window, decided by the window's length alone, and
nothing is sampled unless a chart asked (max_points) over a full window.
"""

from datetime import UTC, datetime, timedelta

from constants.historian import HISTORIAN_RAW_READINGS_MAX_WINDOW
from helpers.sampling.policy import use_plot_values

START = datetime(2026, 1, 15, tzinfo=UTC)


class TestUsePlotValues:
    def test_twenty_four_hours_is_raw(self):
        assert HISTORIAN_RAW_READINGS_MAX_WINDOW == timedelta(days=1)
        assert use_plot_values(START, START + timedelta(days=1), 2000) is False

    def test_one_second_past_twenty_four_hours_takes_plot_values(self):
        assert use_plot_values(START, START + timedelta(days=1, seconds=1), 2000) is True

    def test_short_windows_are_raw(self):
        assert use_plot_values(START, START + timedelta(hours=1), 2000) is False

    def test_without_max_points_nothing_is_sampled(self):
        assert use_plot_values(START, START + timedelta(days=90), None) is False

    def test_without_a_full_window_nothing_is_sampled(self):
        assert use_plot_values(START, None, 2000) is False
        assert use_plot_values(None, START, 2000) is False
