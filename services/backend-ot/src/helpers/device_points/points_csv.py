"""A device's NATIVE points as CSV: the format (columns, labels) and the export.

The parse of an import is points_csv_parse.py, its plan points_csv_plan.py; models are in
schemas/points_csv_models.py.

Pure: no database. The file holds NATIVE points only, so there is no Category column (a file with
one is refused); the other columns are the device page's points table, in its order and with its
headers (the old snake_case names, e.g. `poll_kind`, are read too). One row is one whole point. A
blank optional cell means the default (recorded, scale 1, big, msw_first, the data type's size)
or no value (unit, class, severity, labels), so an import can clear a value.

    Name*, Record, Poll Kind*, Address*, Size, Data Type*, Unit, Scale, Byte Order, Word Order,
    Class, Severity, Enum / Bit Labels

Size must be the data type's size, the registers must end by 65535, and a coil is a bool. "Enum /
Bit Labels" is the table's text: "0=OFF; 3=RUNNING" (enum codes or bitfield bits), only on enum
and bitfield types. Every problem of a file is collected, each with its line and column, so a
user can fix them all at once; nothing is applied while there is one.
"""

import csv
import io
import re
from collections.abc import Sequence
from typing import Literal, cast, get_args

from schemas.api_models.types import DataType, PointClass, Severity, register_size
from schemas.points_csv_models import PollKind, StoredPoint

# (field, header): the device page's points table (web-plusdas DevicePointsGrid), same order.
COLUMNS: tuple[tuple[str, str], ...] = (
    ("name", "Name"),
    ("record", "Record"),
    ("poll_kind", "Poll Kind"),
    ("address", "Address"),
    ("size", "Size"),
    ("data_type", "Data Type"),
    ("unit", "Unit"),
    ("scale_factor", "Scale"),
    ("byte_order", "Byte Order"),
    ("word_order", "Word Order"),
    ("class", "Class"),
    ("severity", "Severity"),
    ("labels", "Enum / Bit Labels"),
)
HEADERS: dict[str, str] = dict(COLUMNS)
CSV_COLUMNS: tuple[str, ...] = tuple(header for _, header in COLUMNS)
REQUIRED_FIELDS: tuple[str, ...] = ("name", "poll_kind", "address", "data_type")
REQUIRED_COLUMNS: tuple[str, ...] = tuple(HEADERS[name] for name in REQUIRED_FIELDS)


def header_key(header: str) -> str:
    """ "Poll Kind", "poll_kind" and "POLL KIND" alike: lower case, words joined by "_"."""
    return re.sub(r"[^a-z0-9]+", "_", header.strip().lower()).strip("_")


# A header cell to its field: the table's header, or the field's own name.
FIELD_BY_HEADER: dict[str, str] = {
    **{header_key(header): name for name, header in COLUMNS},
    **{name: name for name, _ in COLUMNS},
}
# Larger files are refused before parsing (the request body limit is the router's).
MAX_ROWS = 2000
MAX_ADDRESS = 65535
MAX_NAME_LENGTH = 255
MAX_UNIT_LENGTH = 50

POLL_KINDS: tuple[str, ...] = get_args(PollKind)
POINT_CLASSES: tuple[str, ...] = get_args(PointClass)
SEVERITIES: tuple[str, ...] = get_args(Severity)
BYTE_ORDERS = ("big", "little")
WORD_ORDERS = ("msw_first", "lsw_first")
RECORD_VALUES = {"yes": True, "no": False, "true": True, "false": False, "1": True, "0": False}
LABEL_SEPARATOR = "; "
# The fields compared to tell a changed point from an unchanged one (CSV names).
COMPARED_FIELDS: tuple[str, ...] = (
    "poll_kind",
    "address",
    "data_type",
    "scale_factor",
    "unit",
    "byte_order",
    "word_order",
    "class",
    "severity",
    "record",
    "labels",
)


# ---------------------------------------------------------------------------- labels


def label_kind(data_type: str) -> Literal["enum", "bitfield"] | None:
    if data_type.startswith("enum"):
        return "enum"
    if data_type.startswith("bitfield"):
        return "bitfield"
    return None


def _max_label_key(data_type: str) -> int:
    bits = 16 * register_size(cast(DataType, data_type))
    return bits - 1 if label_kind(data_type) == "bitfield" else (1 << bits) - 1


def format_labels(detail: dict[str, str] | None) -> str:
    if not detail:
        return ""
    keys = sorted(
        detail, key=lambda key: (not key.isdigit(), int(key) if key.isdigit() else 0, key)
    )
    return LABEL_SEPARATOR.join(f"{key}={detail[key]}" for key in keys)


def parse_labels(text: str, data_type: str) -> tuple[dict[str, str] | None, str | None]:
    """The labels map, or an error message. Blank = no labels."""
    if not text.strip():
        return None, None
    kind = label_kind(data_type)
    if kind is None:
        return None, f"labels are only for enum and bitfield types, not {data_type}"
    maximum = _max_label_key(data_type)
    noun = "bit" if kind == "bitfield" else "code"
    labels: dict[str, str] = {}
    for part in text.replace("\n", ";").split(";"):
        part = part.strip()
        if not part:
            continue
        key, separator, label = part.partition("=")
        key, label = key.strip(), label.strip()
        if not separator or not key.isdigit():
            return None, f"'{part}' isn't <{noun}>=<label> (e.g. 0=OFF; 3=RUNNING)"
        if int(key) > maximum:
            return None, f"{noun} {int(key)} is outside 0-{maximum} for {data_type}"
        if not label:
            return None, f"{noun} {int(key)} has no label"
        if str(int(key)) in labels:
            return None, f"{noun} {int(key)} is listed twice"
        labels[str(int(key))] = label
    return labels or None, None


# ---------------------------------------------------------------------------- export


def normalize_byte_order(value: str | None) -> str:
    """The decoder reads only "little" as little-endian; anything else is big."""
    return "little" if value == "little" else "big"


def normalize_word_order(value: str | None) -> str:
    return "lsw_first" if value == "lsw_first" else "msw_first"


def _number(value: float) -> str:
    return f"{value:g}" if abs(value) < 1e15 else repr(value)


def _point_values(point: StoredPoint) -> dict[str, str]:
    detail = point.enum_detail if label_kind(point.data_type) == "enum" else point.bitfield_detail
    return {
        "name": point.name,
        "record": "Yes" if point.record_enabled else "No",
        "poll_kind": point.poll_kind or "",
        "address": str(point.address),
        "size": str(point.size),
        "data_type": point.data_type,
        "unit": point.unit or "",
        "scale_factor": _number(point.scale_factor if point.scale_factor is not None else 1.0),
        "byte_order": normalize_byte_order(point.byte_order),
        "word_order": normalize_word_order(point.word_order),
        "class": point.point_class or "",
        "severity": point.severity or "",
        "labels": format_labels(detail if label_kind(point.data_type) else None),
    }


def _write(rows: list[dict[str, str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(CSV_COLUMNS)
    writer.writerows([row[name] for name, _ in COLUMNS] for row in rows)
    return buffer.getvalue()


def template_csv() -> str:
    """The header row only."""
    return _write([])


def points_to_csv(points: Sequence[StoredPoint]) -> str:
    """The device's active NATIVE points, by poll kind then address."""
    native = [p for p in points if p.category == "NATIVE" and p.deleted_at is None]
    native.sort(key=lambda p: (p.poll_kind or "", p.address, p.name))
    return _write([_point_values(point) for point in native])
