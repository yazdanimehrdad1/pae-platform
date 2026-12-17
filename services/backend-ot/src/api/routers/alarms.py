"""System alarm endpoints: a site's alarm definitions (user and profile), the page snapshot and
the event history. Alarms are evaluated by the scheduler job 'alarm_evaluation', not here."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

import db.sites as sites_db
from api.auth import CurrentPrincipal, authorize
from api.error_handling import AppErrorRoute
from constants.auth import AUTH_PERMISSION_EDIT_ALARMS
from helpers.alarms.definitions import (
    create_user_alarm,
    delete_user_alarm,
    list_alarm_definitions,
    update_alarm,
)
from helpers.alarms.events import get_active_alarm_summary, get_alarm_snapshot, query_alarm_events
from schemas.api_models.alarms import (
    ActiveAlarmsSummaryResponse,
    AlarmDefinitionCreateRequest,
    AlarmDefinitionResponse,
    AlarmDefinitionUpdateRequest,
    AlarmEventResponse,
    AlarmSeverity,
    AlarmSnapshotResponse,
)
from utils.exceptions import NotFoundError

router = APIRouter(
    prefix="/alarms", tags=["alarms"], route_class=AppErrorRoute,
    dependencies=[Depends(authorize(AUTH_PERMISSION_EDIT_ALARMS))],
)


@router.get(
    "/active-summary",
    response_model=ActiveAlarmsSummaryResponse,
    summary="Active alarms across the sites the caller can access, by severity",
)
async def get_active_summary(principal: CurrentPrincipal) -> ActiveAlarmsSummaryResponse:
    """How many alarm events are active (raised, not cleared) right now: HIGH, MEDIUM and LOW totals
    over the sites the caller can access, plus those that have any. Cheap enough to poll for an
    app-wide indicator."""
    summary = await get_active_alarm_summary()
    if principal.sees_all_sites:
        return summary
    sites = [site for site in summary.sites if principal.can_access_site(site.site_id)]
    return ActiveAlarmsSummaryResponse(
        high_count=sum(site.high_count for site in sites),
        medium_count=sum(site.medium_count for site in sites),
        low_count=sum(site.low_count for site in sites),
        sites=sites,
    )


@router.get(
    "/site/{site_id}/snapshot",
    response_model=AlarmSnapshotResponse,
    summary="The alarms page for now: alarms, active and recent events, recent log",
)
async def get_snapshot(site_id: int) -> AlarmSnapshotResponse:
    """The site's alarms (user and profile), active events plus those cleared within 6 h, and the
    raise/clear log of those 6 h. `now` is server time, so durations don't depend on a browser clock."""
    return await get_alarm_snapshot(site_id, datetime.now(UTC))


@router.get(
    "/site/{site_id}/events",
    response_model=list[AlarmEventResponse],
    summary="Alarm events over a time range (history)",
)
async def list_events(
    site_id: int,
    start_time: datetime = Query(..., description="Start (ISO, with a UTC offset)"),
    end_time: datetime = Query(..., description="End (ISO, with a UTC offset)"),
    device_id: int | None = Query(None),
    severity: AlarmSeverity | None = Query(None),
    definition_id: int | None = Query(None, description="One alarm's events"),
) -> list[AlarmEventResponse]:
    """Events that overlap [start_time, end_time]: raised before the end and cleared after the
    start, or still active. Newest raise first. A reversed range is 400 (the time-range middleware)."""
    if start_time.tzinfo is None or end_time.tzinfo is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="start_time and end_time need a UTC offset")
    if await sites_db.get_site_by_id(site_id) is None:
        raise NotFoundError(f"Site {site_id} not found")
    return await query_alarm_events(
        site_id, start_time, end_time, device_id=device_id, severity=severity, definition_id=definition_id
    )


@router.get(
    "/site/{site_id}/definitions",
    response_model=list[AlarmDefinitionResponse],
    summary="List a site's alarms (user and profile)",
)
async def list_definitions(
    site_id: int,
    include_deleted: bool = Query(False, description="Include deleted user alarms and retired profile alarms"),
) -> list[AlarmDefinitionResponse]:
    alarms = await list_alarm_definitions(site_id, include_deleted=include_deleted)
    return [AlarmDefinitionResponse.model_validate(alarm) for alarm in alarms]


@router.post(
    "/site/{site_id}/definitions",
    response_model=AlarmDefinitionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user alarm",
)
async def create_definition(site_id: int, body: AlarmDefinitionCreateRequest) -> AlarmDefinitionResponse:
    """
    A threshold (a point against a value or another point, or a bit test; with delay and
    deadband), a comms-stale check on a device, or a multi-point condition (ALL/ANY groups, with a
    delay). The points or device must be active on this site (400); the name is unique per site
    ignoring case (409); at most 20 alarms per site can be enabled (409). An enabled alarm is
    evaluated and shown in Active alarms.
    """
    return AlarmDefinitionResponse.model_validate(await create_user_alarm(site_id, body))


@router.put(
    "/site/{site_id}/definitions/{alarm_id}",
    response_model=AlarmDefinitionResponse,
    summary="Update an alarm",
)
async def update_definition(site_id: int, alarm_id: int, body: AlarmDefinitionUpdateRequest) -> AlarmDefinitionResponse:
    """
    Omitted fields keep their value. A profile alarm (defined in code) accepts only enabled,
    notify_mobile and notify_email (400 otherwise). Enabling more than 20 alarms on the site
    is 409. Disabling an alarm clears its active event. Changing a user alarm's rule (what it
    checks) clears its active event and restarts its delay; the new rule raises again on the next
    evaluation if it holds. Sending the same rule again changes nothing.
    """
    return AlarmDefinitionResponse.model_validate(await update_alarm(site_id, alarm_id, body))


@router.delete(
    "/site/{site_id}/definitions/{alarm_id}",
    response_model=AlarmDefinitionResponse,
    summary="Delete a user alarm",
)
async def delete_definition(site_id: int, alarm_id: int) -> AlarmDefinitionResponse:
    """Permanently delete a user alarm and all its alarm events (its history). Returns the alarm as
    it was. Profile alarms can't be deleted (400); disable them instead."""
    return await delete_user_alarm(site_id, alarm_id)
