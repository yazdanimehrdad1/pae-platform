"""
The poll plan fingerprint: '<count>@<latest>' in UTC to the second, computed only by backend-ot.

Invariants guarded: any change to the count or to the newest update time changes the string; the
time is always UTC whatever zone it came in, and only to the second.
"""

from datetime import UTC, datetime, timedelta, timezone

from edge.fingerprint import format_fingerprint

T0 = datetime(2026, 12, 8, 14, 3, 22, 123456, tzinfo=UTC)


class TestFormat:
    def test_count_at_latest_utc(self) -> None:
        assert format_fingerprint(415, T0) == "415@2026-12-08T14:03:22Z"

    def test_latest_of_several_times(self) -> None:
        assert (
            format_fingerprint(3, T0, T0 + timedelta(seconds=5), None) == "3@2026-12-08T14:03:27Z"
        )

    def test_other_zone_is_converted_to_utc(self) -> None:
        local = T0.astimezone(timezone(timedelta(hours=-8)))
        assert format_fingerprint(1, local) == format_fingerprint(1, T0)

    def test_no_time_at_all(self) -> None:
        assert format_fingerprint(0, None) == "0@none"


class TestChanges:
    def test_an_add_or_delete_moves_the_count(self) -> None:
        assert format_fingerprint(415, T0) != format_fingerprint(416, T0)

    def test_an_edit_moves_the_time(self) -> None:
        assert format_fingerprint(415, T0) != format_fingerprint(415, T0 + timedelta(seconds=1))

    def test_fractions_of_a_second_are_dropped(self) -> None:
        assert format_fingerprint(415, T0) == format_fingerprint(
            415, T0.replace(microsecond=999999)
        )
