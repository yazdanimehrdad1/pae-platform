"""Tool output bounds (tools/bounds.py): what keeps a tool result small enough for Claude's context.

Invariant guarded: content that fits (serialized length <= the limit) passes through unchanged;
one character over becomes a truncated preview of exactly the limit, with the original size and
a hint; sizes count characters, not bytes (non-ASCII kept as is); values JSON can't encode are
sized as their text; long text is cut at the limit and says how much was dropped.
"""

import json
from datetime import UTC, datetime

import pytest

from intelli_gateway.schemas.tools import JSONValue
from intelli_gateway.tools.bounds import bound_output, serialized_size, truncate_text

ROWS: JSONValue = {"rows": [{"name": f"INV{index}.Power", "value": index} for index in range(20)]}
ROWS_CHARS = len(json.dumps(ROWS))


class TestSerializedSize:
    def test_counts_the_json_text(self) -> None:
        assert serialized_size({"a": 1}) == len('{"a": 1}')
        assert serialized_size(ROWS) == ROWS_CHARS

    def test_counts_characters_not_escapes(self) -> None:
        # ensure_ascii=False: "°C" is 2 characters, not a 6-character ° escape.
        assert serialized_size("°C") == len('"°C"')

    def test_values_json_cannot_encode_are_sized_as_text(self) -> None:
        when = datetime(2026, 6, 15, tzinfo=UTC)
        assert serialized_size({"t": when}) == len(json.dumps({"t": str(when)}))  # pyright: ignore[reportArgumentType]


class TestBoundOutput:
    def test_content_at_the_limit_is_unchanged(self) -> None:
        assert bound_output(ROWS, ROWS_CHARS) is ROWS

    def test_one_character_over_is_truncated(self) -> None:
        bounded = bound_output(ROWS, ROWS_CHARS - 1)
        assert isinstance(bounded, dict)
        assert bounded["truncated"] is True
        assert bounded["original_chars"] == ROWS_CHARS
        assert bounded["preview"] == json.dumps(ROWS)[: ROWS_CHARS - 1]
        assert "narrow the request" in str(bounded["hint"])

    def test_the_truncated_result_is_bounded_too(self) -> None:
        # The preview is the limit; the wrapper adds only a fixed overhead.
        large: JSONValue = {"text": "x" * 100_000}
        bounded = bound_output(large, 1_000)
        assert serialized_size(bounded) < 1_000 + 200

    def test_a_zero_limit_keeps_no_preview(self) -> None:
        bounded = bound_output({"a": 1}, 0)
        assert isinstance(bounded, dict) and bounded["preview"] == ""

    @pytest.mark.parametrize("content", [None, 0, "", [], {}])
    def test_small_scalars_and_empties_pass_through(self, content: JSONValue) -> None:
        assert bound_output(content, 10) == content

    def test_non_ascii_is_measured_in_characters(self) -> None:
        content: JSONValue = {"unit": "°C" * 10}
        size = serialized_size(content)
        assert bound_output(content, size) == content
        bounded = bound_output(content, size - 1)
        assert isinstance(bounded, dict) and bounded["truncated"] is True


class TestTruncateText:
    def test_text_at_the_limit_is_unchanged(self) -> None:
        assert truncate_text("abcdef", 6) == "abcdef"
        assert truncate_text("", 0) == ""

    def test_longer_text_is_cut_and_says_how_much(self) -> None:
        assert truncate_text("abcdef", 4) == "abcd\n... [truncated, 2 more characters]"

    def test_a_zero_limit_keeps_only_the_marker(self) -> None:
        assert truncate_text("abc", 0) == "\n... [truncated, 3 more characters]"
