"""
Unit tests for helpers.reads.historian_export: the files of a Historian export.

Guards the CSV layout (a timestamp column in the export's zone with its offset, oldest first,
then one column per point in order; a time a point has no reading at, or a failed read, is an
empty cell), column headers, file names that are safe in a download header, and the zip holding
every trend's CSV under its name.
"""

import csv
import io
import zipfile
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from helpers.reads.historian_export import (
    export_file_name,
    file_part,
    point_header,
    trend_csv,
    zip_files,
)
from schemas.internal_models import ExportColumn, ExportFile

T0 = datetime(2026, 12, 13, 18, 0, tzinfo=UTC)
T1 = datetime(2026, 12, 13, 18, 0, 10, tzinfo=UTC)
T2 = datetime(2026, 12, 13, 18, 0, 20, tzinfo=UTC)
PACIFIC = ZoneInfo("America/Los_Angeles")


def rows_of(content: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(content)))


class TestTrendCsv:
    def test_one_row_per_time_oldest_first_and_empty_cells_for_missing_or_failed(self):
        columns = [
            ExportColumn(header="Battery / SOC (%)", values={T2: 51.5, T0: 50.0}),
            ExportColumn(header="Battery / Power (kW)", values={T1: -12.25, T2: None}),
        ]
        assert rows_of(trend_csv(columns, PACIFIC)) == [
            ["timestamp (America/Los_Angeles)", "Battery / SOC (%)", "Battery / Power (kW)"],
            ["2026-12-13 10:00:00-08:00", "50.0", ""],
            ["2026-12-13 10:00:10-08:00", "", "-12.25"],
            ["2026-12-13 10:00:20-08:00", "51.5", ""],
        ]

    def test_no_readings_is_the_header_only(self):
        columns = [ExportColumn(header="Meter / Energy", values={})]
        assert rows_of(trend_csv(columns, ZoneInfo("UTC"))) == [
            ["timestamp (UTC)", "Meter / Energy"]
        ]

    def test_a_header_with_a_comma_stays_one_cell(self):
        columns = [ExportColumn(header="Relay 1, Main / Breaker", values={T0: 1.0})]
        assert rows_of(trend_csv(columns, ZoneInfo("UTC")))[0][1] == "Relay 1, Main / Breaker"


class TestNames:
    def test_point_header_has_the_unit_only_when_there_is_one(self):
        assert point_header("Battery", "SOC", "%") == "Battery / SOC (%)"
        assert point_header("Relay", "State", None) == "Relay / State"

    def test_file_part_keeps_only_safe_ascii(self):
        assert file_part("CE+T 3 Port 1 – AC Grid") == "CE_T_3_Port_1___AC_Grid"
        assert file_part("Zürich/../x") == "Z_rich_.._x"
        assert file_part("––") == "export"

    def test_export_file_name_uses_the_local_start_date(self):
        local_start = T0.astimezone(ZoneInfo("Asia/Tokyo"))
        assert (
            export_file_name("Site A", "Battery", local_start, "csv")
            == "Site_A-Battery-2026-12-14.csv"
        )


class TestZipFiles:
    def test_every_file_under_its_name_in_order(self):
        files = [
            ExportFile(name="01-a.csv", content="x\n1\n"),
            ExportFile(name="02-b.csv", content="y\n2\n"),
        ]
        with zipfile.ZipFile(io.BytesIO(zip_files(files))) as archive:
            assert archive.namelist() == ["01-a.csv", "02-b.csv"]
            assert archive.read("02-b.csv").decode("utf-8") == "y\n2\n"
