"""
Sorting an edge collector's status report against the current poll plan.

Invariants guarded: only devices the plan lists are kept, once each (the last report of a device
wins); every other device is reported back as dropped, once, in order.
"""

from datetime import UTC, datetime

from edge.device_status import sort_status_report
from schemas.api_models.requests import DeviceScanRanges
from schemas.edge import EdgeDeviceStatus, EdgePollDevice, EdgePollPlan, EdgeStatusReport
from unit.site_fixtures import SITE_ID

CHECKED_AT = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)


def planned_device(device_id: int) -> EdgePollDevice:
    return EdgePollDevice(
        device_id=device_id, name=f"device-{device_id}", host="10.0.0.1", port=502, server_address=1,
        modbus_address_mode="zero_based", scan_ranges=DeviceScanRanges(), points=[],
    )


PLAN = EdgePollPlan(site_id=SITE_ID, fingerprint="0@none", devices=[planned_device(1), planned_device(2)])


def status(device_id: int, state: str = "ok", error: str | None = None) -> EdgeDeviceStatus:
    return EdgeDeviceStatus.model_validate(
        {"device_id": device_id, "state": state, "checked_at": CHECKED_AT, "error": error}
    )


def report(*statuses: EdgeDeviceStatus) -> EdgeStatusReport:
    return EdgeStatusReport(fingerprint="0@none", queue_depth=0, devices=list(statuses))


class TestSortStatusReport:
    def test_planned_devices_are_kept(self) -> None:
        sorted_status = sort_status_report(PLAN, report(status(1), status(2, "failing", "timeout")))
        assert [(kept.device_id, kept.state) for kept in sorted_status.devices] == [(1, "ok"), (2, "failing")]
        assert sorted_status.rejected_device_ids == []

    def test_devices_not_in_the_plan_are_dropped_once_each(self) -> None:
        sorted_status = sort_status_report(PLAN, report(status(9), status(1), status(7), status(9)))
        assert [kept.device_id for kept in sorted_status.devices] == [1]
        assert sorted_status.rejected_device_ids == [7, 9]

    def test_the_last_report_of_a_device_wins(self) -> None:
        sorted_status = sort_status_report(PLAN, report(status(1, "ok"), status(1, "partial", "range 300 failed")))
        assert [(kept.state, kept.error) for kept in sorted_status.devices] == [("partial", "range 300 failed")]

    def test_an_empty_report_keeps_nothing(self) -> None:
        sorted_status = sort_status_report(PLAN, report())
        assert (sorted_status.devices, sorted_status.rejected_device_ids) == ([], [])
