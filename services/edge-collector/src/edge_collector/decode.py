"""Registers to values: this box's own copy of backend-ot's decode rules (no code is shared).

contracts/modbus/backend-ot.decode-cases.json holds the rules in words and the cases both copies must
agree on; tests/test_decode_cases.py runs every case through this module.
"""

import struct

from edge_collector.schemas.backend_ot import EdgePollPoint

RegisterMap = dict[int, int | bool]

_UNSIGNED = {
    "uint16", "raw", "status_word16", "status_word32", "bitfield16", "bitfield32", "enum16", "enum32",
    "uint32", "uint64",
}
_SIGNED = {"int16", "int32", "int64"}


def _to_bytes(registers: list[int], byte_order: str) -> bytes:
    swap = byte_order == "little"
    return b"".join(int(register).to_bytes(2, byteorder="little" if swap else "big", signed=False) for register in registers)


def decode_registers(
    registers: list[int], data_type: str, byte_order: str, word_order: str, scale_factor: float | None
) -> float | bool | None:
    """The value backend-ot would store for these registers; None when they can't be decoded."""
    ordered = list(reversed(registers)) if word_order == "lsw_first" else list(registers)
    kind = data_type.lower()
    try:
        raw = _to_bytes(ordered, byte_order)
        value: int | float
        if kind == "bool":
            return bool(ordered[0])
        if kind in _UNSIGNED:
            value = int.from_bytes(raw, byteorder="big", signed=False)
        elif kind in _SIGNED:
            value = int.from_bytes(raw, byteorder="big", signed=True)
        elif kind == "float32":
            value = struct.unpack(">f", raw)[0]
        elif kind == "float64":
            value = struct.unpack(">d", raw)[0]
        else:
            return None
    except (struct.error, OverflowError, IndexError, ValueError, TypeError):
        return None
    return float(round(value * (scale_factor or 1.0), 5))


def decode_point(point: EdgePollPoint, register_map: RegisterMap) -> float | bool | None:
    """The point's value from the registers read; None when one of its registers is missing."""
    if not register_map:
        return None
    size = point.size or 1  # as backend-ot: a size of 0 reads one register
    if size < 1:
        return None
    addresses = range(point.address, point.address + size)
    if any(address not in register_map for address in addresses):
        return None
    return decode_registers(
        [int(register_map[address]) for address in addresses],
        point.data_type or "uint16",
        point.byte_order or "big",
        point.word_order or "msw_first",
        point.scale_factor,
    )
