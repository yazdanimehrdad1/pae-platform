"""The decode test cases backend-ot publishes for every other copy of its decode logic.

`make contract` writes them to `contracts/modbus/backend-ot.decode-cases.json`. Each expected value is
what the cloud poller's own path (helpers.modbus.modbus_data_mapping.map_modbus_data_to_device_points)
stores for the case, so the file can't disagree with backend-ot. The edge collector must give the same
value for every case. `tests/unit/test_decode_cases_contract.py` fails while the file is stale.
"""

import json
from datetime import UTC, datetime

from helpers.modbus.modbus_data_mapping import map_modbus_data_to_device_points
from schemas.db_models.orm_models import DevicePoint
from schemas.internal_models import RegisterMap
from schemas.tests_models import DecodeCase, DecodeCaseInput, DecodeCasesContract

CONTRACT_VERSION = "1"

RULES = [
    "registers[i] is the register at the point's address + i; a point needs `size` registers, and any missing one makes it unreadable (null).",
    "word_order 'lsw_first' reverses the point's registers first; any other value keeps them (msw_first).",
    "Each register becomes 2 bytes: byte_order 'little' swaps them; any other value (including 'little-endian') is big-endian.",
    "The bytes are then read big-endian as the data_type (case-insensitive): bool = first register (after word order) != 0; uint16/raw/status_word16/status_word32/bitfield16/bitfield32/enum16/enum32/uint32/uint64 unsigned; int16/int32/int64 signed; float32/float64 IEEE 754.",
    "An unknown data_type, or bytes that don't fit it, is unreadable (null).",
    "Numbers (not bool) are multiplied by scale_factor (null or 0 means 1) and rounded to 5 decimals.",
]

CASES = [
    DecodeCaseInput(name="uint16", registers=[1234], size=1, data_type="uint16"),
    DecodeCaseInput(name="uint16 scaled", registers=[1234], size=1, data_type="uint16", scale_factor=0.1),
    DecodeCaseInput(name="uint16 upper-case type", registers=[7], size=1, data_type="UINT16"),
    DecodeCaseInput(name="int16 negative", registers=[65535], size=1, data_type="int16"),
    DecodeCaseInput(name="int16 min scaled", registers=[32768], size=1, data_type="int16", scale_factor=0.01),
    DecodeCaseInput(name="uint32 msw_first", registers=[1, 2], size=2, data_type="uint32"),
    DecodeCaseInput(name="uint32 lsw_first", registers=[2, 1], size=2, data_type="uint32", word_order="lsw_first"),
    DecodeCaseInput(name="int32 negative", registers=[65535, 65534], size=2, data_type="int32"),
    DecodeCaseInput(name="float32", registers=[0x4148, 0x0000], size=2, data_type="float32"),
    DecodeCaseInput(name="float32 lsw_first", registers=[0x0000, 0x4148], size=2, data_type="float32", word_order="lsw_first"),
    DecodeCaseInput(name="float32 little byte order", registers=[0x4841, 0x0000], size=2, data_type="float32", byte_order="little"),
    DecodeCaseInput(name="float32 'little-endian' is big", registers=[0x4148, 0x0000], size=2, data_type="float32", byte_order="little-endian"),
    DecodeCaseInput(name="float32 scaled", registers=[0x4148, 0x0000], size=2, data_type="float32", scale_factor=0.5),
    DecodeCaseInput(name="float32 fraction rounded", registers=[0x3DCC, 0xCCCD], size=2, data_type="float32"),
    DecodeCaseInput(name="uint64", registers=[0, 0, 1, 0], size=4, data_type="uint64"),
    DecodeCaseInput(name="int64 negative", registers=[65535, 65535, 65535, 65535], size=4, data_type="int64"),
    DecodeCaseInput(name="float64", registers=[0x4029, 0, 0, 0], size=4, data_type="float64"),
    DecodeCaseInput(name="bool false", registers=[0], size=1, data_type="bool"),
    DecodeCaseInput(name="bool true", registers=[5], size=1, data_type="bool"),
    DecodeCaseInput(name="bool not scaled", registers=[1], size=1, data_type="bool", scale_factor=10),
    DecodeCaseInput(name="bitfield16", registers=[0b1010], size=1, data_type="bitfield16"),
    DecodeCaseInput(name="enum16", registers=[3], size=1, data_type="enum16"),
    DecodeCaseInput(name="status_word16", registers=[0xFFFF], size=1, data_type="status_word16"),
    DecodeCaseInput(name="raw", registers=[7], size=1, data_type="raw"),
    DecodeCaseInput(name="scale 0 means 1", registers=[42], size=1, data_type="uint16", scale_factor=0),
    DecodeCaseInput(name="tiny scale rounds to 0", registers=[1], size=1, data_type="uint16", scale_factor=0.000001),
    DecodeCaseInput(name="unknown data type", registers=[1], size=1, data_type="string"),
    DecodeCaseInput(name="missing register", registers=[1], size=2, data_type="uint32"),
    DecodeCaseInput(name="float32 with one register", registers=[0x4148], size=1, data_type="float32"),
]


def decode_like_backend_ot(case: DecodeCaseInput) -> float | int | bool | None:
    """The value the cloud poller stores for this case."""
    point = DevicePoint(
        id=1,
        name=case.name,
        address=0,
        size=case.size,
        data_type=case.data_type,
        byte_order=case.byte_order,
        word_order=case.word_order,
        scale_factor=case.scale_factor,
        category="NATIVE",
        record_enabled=True,
    )
    register_map = RegisterMap(values=dict(enumerate(case.registers)))
    (reading,) = map_modbus_data_to_device_points(datetime.now(UTC), [point], register_map)
    value: float | int | bool | None = reading.derived_value
    return value


def build_decode_cases() -> DecodeCasesContract:
    return DecodeCasesContract(
        contract="backend-ot decode cases",
        version=CONTRACT_VERSION,
        rules=RULES,
        cases=[DecodeCase(**case.model_dump(), expected=decode_like_backend_ot(case)) for case in CASES],
    )


def render_decode_cases() -> str:
    """Deterministic JSON text: 2-space indent, trailing newline."""
    return json.dumps(build_decode_cases().model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
