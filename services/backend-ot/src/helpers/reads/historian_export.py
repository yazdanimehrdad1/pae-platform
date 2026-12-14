"""The files of a Historian export (POST /api/historian-exports/site/...): one CSV per trend,
several zipped together. Pure: the controller (api.controllers.historian_exports) reads the readings.

A CSV has one row per timestamp any of its points has a reading at, oldest first, and one column
per point; a point without a reading at that time, or whose read failed, leaves its cell empty.
"""

import csv
import io
import zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

from schemas.internal_models import ExportColumn, ExportFile


def point_header(device_name: str, point_name: str, unit: str | None) -> str:
    """'Battery 1 / SOC (%)': the device and point, and the unit when it has one."""
    header = f"{device_name} / {point_name}"
    return f"{header} ({unit})" if unit else header


def file_part(name: str) -> str:
    """A name as part of a file name: ASCII letters, digits, '-', '_' and '.', the rest '_'."""
    cleaned = "".join(ch if (ch.isascii() and ch.isalnum()) or ch in "-_." else "_" for ch in name)
    return cleaned.strip("._") or "export"


def _cell(value: float | None) -> str:
    return "" if value is None else repr(value)


def trend_csv(columns: list[ExportColumn], zone: ZoneInfo) -> str:
    """The trend's CSV: a timestamp column (in `zone`, with its UTC offset), then the points."""
    timestamps = sorted({timestamp for column in columns for timestamp in column.values})
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([f"timestamp ({zone.key})", *(column.header for column in columns)])
    for timestamp in timestamps:
        local = timestamp.astimezone(zone).isoformat(sep=" ", timespec="seconds")
        writer.writerow([local, *(_cell(column.values.get(timestamp)) for column in columns)])
    return output.getvalue()


def zip_files(files: list[ExportFile]) -> bytes:
    """The files in one zip archive, in order."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            archive.writestr(file.name, file.content)
    return buffer.getvalue()


def export_file_name(site_name: str, label: str, start_time: datetime, extension: str) -> str:
    """'Site_A-Battery-2026-12-13.csv': the site, the trend (or 'historian'), the window's start date."""
    return f"{file_part(site_name)}-{file_part(label)}-{start_time.date().isoformat()}.{extension}"
