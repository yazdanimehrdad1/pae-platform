"""Plan a points CSV import (rows from points_csv_parse.py): what it would create, update, leave
or find missing on the device, and the problems only the device's points reveal. Pure: no database."""

from collections import defaultdict
from collections.abc import Sequence

from helpers.device_points.points_csv import (
    COMPARED_FIELDS,
    HEADERS,
    label_kind,
    normalize_byte_order,
    normalize_word_order,
)
from schemas.points_csv_models import CsvPoint, CsvProblem, ImportPlan, RegisterRange, StoredPoint


def _stored_values(point: StoredPoint) -> dict[str, object]:
    kind = label_kind(point.data_type)
    return {
        "poll_kind": point.poll_kind,
        "address": point.address,
        "data_type": point.data_type,
        "scale_factor": point.scale_factor if point.scale_factor is not None else 1.0,
        "unit": point.unit or None,
        "byte_order": normalize_byte_order(point.byte_order),
        "word_order": normalize_word_order(point.word_order),
        "class": point.point_class,
        "severity": point.severity,
        "record": point.record_enabled,
        "labels": (point.enum_detail if kind == "enum" else point.bitfield_detail if kind else None)
        or None,
    }


def _csv_values(point: CsvPoint) -> dict[str, object]:
    return {
        "poll_kind": point.poll_kind,
        "address": point.address,
        "data_type": point.data_type,
        "scale_factor": point.scale_factor,
        "unit": point.unit,
        "byte_order": point.byte_order,
        "word_order": point.word_order,
        "class": point.point_class,
        "severity": point.severity,
        "record": point.record_enabled,
        "labels": point.enum_detail or point.bitfield_detail,
    }


def changed_fields(stored: StoredPoint, point: CsvPoint) -> list[str]:
    before, after = _stored_values(stored), _csv_values(point)
    return [HEADERS[name] for name in COMPARED_FIELDS if before[name] != after[name]]

def _overlap_problems(ranges: list[RegisterRange]) -> list[CsvProblem]:
    problems: list[CsvProblem] = []
    by_kind: dict[str, list[RegisterRange]] = defaultdict(list)
    for item in ranges:
        by_kind[item.poll_kind].append(item)
    for kind, group in by_kind.items():
        group.sort(key=lambda item: (item.first, item.line or 0))
        for index, current in enumerate(group):
            for previous in group[:index]:
                if previous.last < current.first:
                    continue
                culprit, other = (
                    (current, previous) if current.line is not None else (previous, current)
                )
                if culprit.line is None:
                    continue
                where = (
                    "a point already on the device" if other.line is None else f"line {other.line}"
                )
                problems.append(
                    CsvProblem(
                        culprit.line,
                        HEADERS["address"],
                        f"'{culprit.name}' ({kind} {culprit.first}-{culprit.last}) overlaps "
                        f"'{other.name}' ({other.first}-{other.last}, {where})",
                    )
                )
    return problems


def plan_import(
    points: list[CsvPoint], existing: Sequence[StoredPoint], *, delete_missing: bool
) -> ImportPlan:
    """What importing `points` onto a device with `existing` points would do.

    Problems: a row named like the device's standardized, virtual or profile point (those aren't
    NATIVE points the file can set), and registers that would overlap, among the file's rows or
    with a NATIVE point the import leaves in place."""
    plan = ImportPlan()
    by_name = {point.name: point for point in existing}
    in_file = {point.name for point in points}

    planned: set[str] = set()
    for point in points:
        if point.name in planned:
            continue  # a repeated name is the parser's problem; plan the first row only
        planned.add(point.name)
        stored = by_name.get(point.name)
        if stored is not None and (stored.category != "NATIVE" or stored.profile_point_key):
            owner = "the site profile's" if stored.profile_point_key else f"a {stored.category}"
            plan.problems.append(
                CsvProblem(
                    point.line,
                    HEADERS["name"],
                    f"'{point.name}' is {owner} point on this device; rename the row",
                )
            )
            continue
        if stored is None:
            plan.created.append(point)
        elif stored.deleted_at is not None:
            plan.updated.append((point, ["restored", *changed_fields(stored, point)]))
        elif changes := changed_fields(stored, point):
            plan.updated.append((point, changes))
        else:
            plan.unchanged.append(point)

    plan.missing = sorted(
        point.name
        for point in existing
        if point.category == "NATIVE"
        and point.deleted_at is None
        and not point.profile_point_key
        and point.name not in in_file
    )
    kept = [
        RegisterRange(
            point.name, point.poll_kind or "", point.address, point.address + point.size - 1, None
        )
        for point in existing
        if point.category == "NATIVE"
        and point.deleted_at is None
        and point.name not in in_file
        and not (delete_missing and point.name in plan.missing)
    ]
    incoming = [
        RegisterRange(
            point.name, point.poll_kind, point.address, point.address + point.size - 1, point.line
        )
        for point in points
    ]
    plan.problems += _overlap_problems(kept + incoming)
    return plan
