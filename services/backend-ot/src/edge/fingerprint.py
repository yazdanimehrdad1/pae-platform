"""The poll plan fingerprint: '<count>@<latest>', computed by backend-ot only.

count  = the NATIVE points in the plan's scope (not deleted, on poll-enabled devices that aren't deleted).
latest = the newest updated_at among those points, their devices, and the box's pairing, in UTC with
         microseconds: '415@2026-12-08T14:03:22.123456Z'.

An edit moves latest; an add or a delete moves count. Database triggers set updated_at on every write
to devices and device_points (migration 029), so no write path can skip it. Microseconds, not seconds:
two edits in the same second would otherwise share a fingerprint.
"""

from datetime import UTC, datetime


def format_fingerprint(point_count: int, *update_times: datetime | None) -> str:
    """The fingerprint of a plan with point_count points whose newest change is the latest of update_times."""
    known = [moment for moment in update_times if moment is not None]
    if not known:
        return f"{point_count}@none"
    latest = max(moment.astimezone(UTC) for moment in known)
    return f"{point_count}@{latest.strftime('%Y-%m-%dT%H:%M:%S.%fZ')}"
