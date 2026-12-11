"""Check an edge collector's status report against the current poll plan.

The box reports each device of the plan it holds. A device the current plan no longer lists (deleted,
polling turned off) is dropped, so the UI shows only devices the box is still meant to read.
"""

from pydantic import BaseModel

from schemas.edge import EdgeDeviceStatus, EdgePollPlan, EdgeStatusReport


class SortedStatus(BaseModel):
    """A report split into the devices to keep and those dropped."""

    devices: list[EdgeDeviceStatus]
    rejected_device_ids: list[int]


def sort_status_report(plan: EdgePollPlan, report: EdgeStatusReport) -> SortedStatus:
    """Keep the devices the plan lists, once each (the last one reported wins; pure)."""
    planned = {device.device_id for device in plan.devices}
    kept: dict[int, EdgeDeviceStatus] = {}
    rejected: set[int] = set()
    for status in report.devices:
        if status.device_id in planned:
            kept[status.device_id] = status
        else:
            rejected.add(status.device_id)
    return SortedStatus(devices=list(kept.values()), rejected_device_ids=sorted(rejected))
