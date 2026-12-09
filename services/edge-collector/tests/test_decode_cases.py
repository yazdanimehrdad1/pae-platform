"""
The box decodes registers exactly as backend-ot does.

Invariant guarded: every case in contracts/modbus/backend-ot.decode-cases.json (published by
backend-ot from its own decode path) gives the same value here. When backend-ot changes its decoder,
the file changes and this fails until this copy follows.
"""

import json
from pathlib import Path

import pytest

from edge_collector.decode import decode_point
from edge_collector.poll import _as_number
from edge_collector.schemas.backend_ot import EdgePollPoint

# services/edge-collector/tests/ -> monorepo root (contracts/ is the only shared directory).
DECODE_CASES = Path(__file__).resolve().parents[3] / "contracts" / "modbus" / "backend-ot.decode-cases.json"
CONTRACT = json.loads(DECODE_CASES.read_text(encoding="utf-8"))


def test_contract_version_is_known() -> None:
    assert CONTRACT["contract"] == "backend-ot decode cases"
    assert CONTRACT["version"] == "1", "a new decode-cases version: read its rules and update decode.py"


@pytest.mark.parametrize("case", CONTRACT["cases"], ids=[case["name"] for case in CONTRACT["cases"]])
def test_case(case: dict) -> None:
    point = EdgePollPoint(
        device_point_id=1,
        name=case["name"],
        address=0,
        size=case["size"],
        data_type=case["data_type"],
        byte_order=case["byte_order"],
        word_order=case["word_order"],
        scale_factor=case["scale_factor"],
        record_enabled=True,
    )
    decoded = decode_point(point, dict(enumerate(case["registers"])))
    expected = case["expected"]
    if expected is None:
        assert decoded is None
    else:
        assert decoded == expected
        # What the box sends: a number (bool as 1.0 / 0.0, as backend-ot stores it).
        assert _as_number(decoded) == float(expected)
