"""
The published decode test cases match what backend-ot stores.

Invariant guarded: ``contracts/modbus/backend-ot.decode-cases.json`` is exactly what ``make contract``
would write now, so the edge collector (which must pass every case) never checks itself against a
decoder backend-ot no longer has.
"""

from pathlib import Path

from decode_cases import CASES, build_decode_cases, render_decode_cases
from schemas.tests_models import DecodeCasesContract

DECODE_CASES_PATH = (
    Path(__file__).resolve().parents[4] / "contracts" / "modbus" / "backend-ot.decode-cases.json"
)


class TestDecodeCasesContract:
    def test_committed_file_is_current(self) -> None:
        assert DECODE_CASES_PATH.exists(), "missing decode cases: run `make -C services/backend-ot contract`"
        assert DECODE_CASES_PATH.read_bytes().decode("utf-8") == render_decode_cases(), (
            "decode cases are stale: run `make -C services/backend-ot contract` and commit the result"
        )

    def test_file_parses_strictly(self) -> None:
        contract = DecodeCasesContract.model_validate_json(DECODE_CASES_PATH.read_text(encoding="utf-8"))
        assert len(contract.cases) == len(CASES)

    def test_case_names_are_unique(self) -> None:
        names = [case.name for case in CASES]
        assert len(names) == len(set(names))


class TestDecodeRulesPinned:
    """A few rules a reimplementation is likely to get wrong; the file must say what backend-ot does."""

    def _expected(self, name: str) -> float | int | bool | None:
        return next(case.expected for case in build_decode_cases().cases if case.name == name)

    def test_only_little_swaps_bytes(self) -> None:
        assert self._expected("float32 little byte order") == 12.5
        assert self._expected("float32 'little-endian' is big") == 12.5

    def test_scale_zero_means_one(self) -> None:
        assert self._expected("scale 0 means 1") == 42

    def test_unreadable_is_null(self) -> None:
        assert self._expected("missing register") is None
        assert self._expected("unknown data type") is None
        assert self._expected("float32 with one register") is None

    def test_bool_is_not_scaled(self) -> None:
        assert self._expected("bool not scaled") is True
