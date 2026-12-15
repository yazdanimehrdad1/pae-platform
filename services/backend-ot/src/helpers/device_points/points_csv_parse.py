"""Parse a points CSV (the format: points_csv.py): every valid row and every problem of the file,
each problem with its line and column, so a user can fix them all at once. Pure: no database."""

import csv
import io
from typing import cast

from constants.points_csv import (
    POINTS_CSV_BYTE_ORDERS,
    POINTS_CSV_MAX_NAME_LENGTH,
    POINTS_CSV_MAX_REGISTER_ADDRESS,
    POINTS_CSV_MAX_ROWS,
    POINTS_CSV_MAX_UNIT_LENGTH,
    POINTS_CSV_RECORD_VALUES,
    POINTS_CSV_WORD_ORDERS,
)
from helpers.device_points.points_csv import (
    COLUMNS,
    CSV_COLUMNS,
    FIELD_BY_HEADER,
    HEADERS,
    POINT_CLASSES,
    POLL_KINDS,
    REQUIRED_FIELDS,
    SEVERITIES,
    header_key,
    label_kind,
    parse_labels,
)
from schemas.api_models.types import (
    SUPPORTED_DATA_TYPES,
    DataType,
    PointClass,
    Severity,
    register_size,
)
from schemas.points_csv_models import CsvPoint, CsvProblem, PollKind


def _choice(
    raw: str, allowed: tuple[str, ...], field_name: str, *, upper: bool = False
) -> tuple[str | None, str | None]:
    value = raw.strip().upper() if upper else raw.strip().lower()
    if not value:
        return None, None
    if value not in allowed:
        return None, f"{HEADERS[field_name]} '{raw.strip()}' isn't one of {', '.join(allowed)}"
    return value, None


def _parse_row(line: int, raw: dict[str, str], problems: list[CsvProblem]) -> CsvPoint | None:
    def problem(field_name: str, message: str) -> None:
        problems.append(CsvProblem(line, HEADERS[field_name], message))

    count = len(problems)
    name = raw.get("name", "").strip()
    if not name:
        problem("name", "Name is required")
    elif len(name) > POINTS_CSV_MAX_NAME_LENGTH:
        problem("name", f"Name is longer than {POINTS_CSV_MAX_NAME_LENGTH} characters")

    record_text = raw.get("record", "").strip().lower()
    record_enabled = True
    if record_text:
        if record_text not in POINTS_CSV_RECORD_VALUES:
            problem("record", f"Record '{raw.get('record', '').strip()}' isn't Yes or No")
        else:
            record_enabled = POINTS_CSV_RECORD_VALUES[record_text]

    poll_kind, error = _choice(raw.get("poll_kind", ""), POLL_KINDS, "poll_kind")
    if error:
        problem("poll_kind", error)
    elif poll_kind is None:
        problem("poll_kind", "Poll Kind is required (holding, input or coils)")

    address: int | None = None
    address_text = raw.get("address", "").strip()
    if not address_text:
        problem("address", "Address is required")
    elif not address_text.isdigit() or int(address_text) > POINTS_CSV_MAX_REGISTER_ADDRESS:
        problem(
            "address",
            f"Address '{address_text}' isn't a whole number from 0 to {POINTS_CSV_MAX_REGISTER_ADDRESS}",
        )
    else:
        address = int(address_text)

    data_type_text = raw.get("data_type", "").strip().lower()
    if not data_type_text:
        problem("data_type", "Data Type is required")
    elif data_type_text not in SUPPORTED_DATA_TYPES:
        problem(
            "data_type",
            f"Data Type '{data_type_text}' isn't one of {', '.join(sorted(SUPPORTED_DATA_TYPES))}",
        )

    # The size follows from the data type; a filled-in Size must agree with it.
    size_text = raw.get("size", "").strip()
    if data_type_text in SUPPORTED_DATA_TYPES:
        expected = register_size(cast(DataType, data_type_text))
        if size_text and (not size_text.isdigit() or int(size_text) != expected):
            problem("size", f"Size of a {data_type_text} is {expected} (or leave it blank)")
        if address is not None and address + expected - 1 > POINTS_CSV_MAX_REGISTER_ADDRESS:
            problem(
                "address",
                f"a {data_type_text} at {address} would run past register {POINTS_CSV_MAX_REGISTER_ADDRESS}",
            )
        # A coil is one bit: the poller reads coils as on/off.
        if poll_kind == "coils" and data_type_text != "bool":
            problem("data_type", f"a coil is a bool, not {data_type_text}")

    unit = raw.get("unit", "").strip() or None
    if unit is not None and len(unit) > POINTS_CSV_MAX_UNIT_LENGTH:
        problem("unit", f"Unit is longer than {POINTS_CSV_MAX_UNIT_LENGTH} characters")

    scale_factor = 1.0
    scale_text = raw.get("scale_factor", "").strip()
    if scale_text:
        try:
            scale_factor = float(scale_text)
        except ValueError:
            problem("scale_factor", f"Scale '{scale_text}' isn't a number")
        else:
            if scale_factor != scale_factor or scale_factor in (float("inf"), float("-inf")):
                problem("scale_factor", "Scale must be a finite number")
            elif scale_factor == 0:
                problem("scale_factor", "Scale can't be 0")

    byte_order, error = _choice(raw.get("byte_order", ""), POINTS_CSV_BYTE_ORDERS, "byte_order")
    if error:
        problem("byte_order", error)
    word_order, error = _choice(raw.get("word_order", ""), POINTS_CSV_WORD_ORDERS, "word_order")
    if error:
        problem("word_order", error)
    point_class, error = _choice(raw.get("class", ""), POINT_CLASSES, "class", upper=True)
    if error:
        problem("class", error)
    severity, error = _choice(raw.get("severity", ""), SEVERITIES, "severity", upper=True)
    if error:
        problem("severity", error)

    enum_detail: dict[str, str] | None = None
    bitfield_detail: dict[str, str] | None = None
    if data_type_text in SUPPORTED_DATA_TYPES:
        labels, error = parse_labels(raw.get("labels", ""), data_type_text)
        if error:
            problem("labels", error)
        elif label_kind(data_type_text) == "enum":
            enum_detail = labels
        elif label_kind(data_type_text) == "bitfield":
            bitfield_detail = labels

    if len(problems) > count or address is None or poll_kind is None:
        return None
    return CsvPoint(
        line=line,
        name=name,
        poll_kind=cast(PollKind, poll_kind),
        address=address,
        data_type=cast(DataType, data_type_text),
        scale_factor=scale_factor,
        unit=unit,
        byte_order=byte_order or "big",
        word_order=word_order or "msw_first",
        point_class=cast(PointClass | None, point_class),
        severity=cast(Severity | None, severity),
        record_enabled=record_enabled,
        enum_detail=enum_detail,
        bitfield_detail=bitfield_detail,
    )


def parse_points_csv(text: str) -> tuple[list[CsvPoint], list[CsvProblem]]:
    """Every valid row and every problem of the file (rows with a problem aren't returned)."""
    text = text.removeprefix("﻿")  # Excel's UTF-8 byte order mark
    if not text.strip():
        return [], [CsvProblem(None, None, "the file is empty")]
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except csv.Error as error:
        return [], [CsvProblem(1, None, f"the header can't be read: {error}")]
    # Each header cell's field ("" for a blank header cell, None for an unknown one).
    columns = [FIELD_BY_HEADER.get(header_key(cell)) if cell.strip() else "" for cell in header]
    problems: list[CsvProblem] = []
    unknown = [cell.strip() for cell, column in zip(header, columns, strict=True) if column is None]
    if any(header_key(cell) == "category" for cell in unknown):
        problems.append(
            CsvProblem(
                1,
                "Category",
                "remove the Category column: the file holds NATIVE points only (standardized and "
                "virtual points are edited on the device page)",
            )
        )
        unknown = [cell for cell in unknown if header_key(cell) != "category"]
    if unknown:
        problems.append(
            CsvProblem(
                1,
                None,
                f"unknown column(s) {', '.join(unknown)}; the columns are {', '.join(CSV_COLUMNS)}",
            )
        )
    duplicated = [HEADERS[name] for name, _ in COLUMNS if columns.count(name) > 1]
    if duplicated:
        problems.append(CsvProblem(1, None, f"column(s) listed twice: {', '.join(duplicated)}"))
    missing = [HEADERS[name] for name in REQUIRED_FIELDS if name not in columns]
    if missing:
        problems.append(CsvProblem(1, None, f"missing required column(s): {', '.join(missing)}"))
    if problems:
        return [], problems

    points: list[CsvPoint] = []
    rows = 0
    try:
        for cells in reader:
            if not any(cell.strip() for cell in cells):
                continue
            rows += 1
            if rows > POINTS_CSV_MAX_ROWS:
                problems.append(
                    CsvProblem(reader.line_num, None, f"more than {POINTS_CSV_MAX_ROWS} rows")
                )
                break
            if len(cells) > len(columns):
                problems.append(
                    CsvProblem(
                        reader.line_num, None, f"{len(cells)} cells but {len(columns)} columns"
                    )
                )
                continue
            raw = {
                column: cells[index] if index < len(cells) else ""
                for index, column in enumerate(columns)
                if column
            }
            point = _parse_row(reader.line_num, raw, problems)
            if point is not None:
                points.append(point)
    except csv.Error as error:
        problems.append(CsvProblem(reader.line_num, None, f"the file can't be read: {error}"))
    if rows == 0 and not problems:
        problems.append(CsvProblem(None, None, "the file has no points"))

    first_line: dict[str, int] = {}
    for point in points:
        if point.name in first_line:
            problems.append(
                CsvProblem(
                    point.line,
                    HEADERS["name"],
                    f"'{point.name}' is also on line {first_line[point.name]}",
                )
            )
        else:
            first_line[point.name] = point.line
    return points, problems
