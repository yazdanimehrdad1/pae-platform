"""What an edge collector calls: its poll plan, the plan's fingerprint, and readings uploads.

Authenticated by the box's own token (Authorization: Bearer <token>), not by a user login: nginx
forwards /api/edge/ without its login check. A box works only while its site is in edge mode.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.controllers.edge import (
    authenticate_edge_collector,
    get_fingerprint,
    get_poll_plan,
    report_status,
    upload_readings,
)
from api.error_handling import AppErrorRoute
from schemas.edge import (
    EdgeFingerprintResponse,
    EdgePollPlan,
    EdgeReadingsResult,
    EdgeReadingsUpload,
    EdgeStatusReport,
    EdgeStatusResult,
)
from schemas.edge.internal import EdgeCollector

router = APIRouter(prefix="/edge", route_class=AppErrorRoute)

_bearer = HTTPBearer(auto_error=False, description="The edge collector's token, from pairing")

_BOX_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"description": "Missing or unknown token (unpaired, or the token was replaced)"},
    409: {"description": "The box's site is not in edge mode"},
}

SoftwareVersion = Annotated[
    str | None,
    Header(alias="X-Edge-Collector-Version", max_length=64, description="The edge collector's version"),
]


async def _collector(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> EdgeCollector:
    return await authenticate_edge_collector(credentials.credentials if credentials is not None else None)


Collector = Annotated[EdgeCollector, Depends(_collector)]


@router.get(
    "/poll-plan",
    response_model=EdgePollPlan,
    responses=_BOX_ERRORS,
    summary="The box's poll plan",
)
async def get_poll_plan_endpoint(collector: Collector, software_version: SoftwareVersion = None) -> EdgePollPlan:
    """The devices and NATIVE points the box reads, how to reach and decode them, and the list's
    fingerprint. The box keeps it on disk and fetches it again when the fingerprint changes."""
    return await get_poll_plan(collector, software_version)


@router.get(
    "/poll-plan/fingerprint",
    response_model=EdgeFingerprintResponse,
    responses=_BOX_ERRORS,
    summary="The current fingerprint of the box's poll plan",
)
async def get_fingerprint_endpoint(
    collector: Collector,
    software_version: SoftwareVersion = None,
    box_fingerprint: Annotated[
        str | None,
        Header(alias="X-Edge-Plan-Fingerprint", max_length=64, description="The fingerprint of the plan the box holds"),
    ] = None,
) -> EdgeFingerprintResponse:
    """The cheap check: when the answer differs from the box's, it fetches the plan."""
    return await get_fingerprint(collector, software_version, box_fingerprint)


@router.post(
    "/readings",
    response_model=EdgeReadingsResult,
    responses=_BOX_ERRORS,
    summary="Upload readings taken on site",
)
async def upload_readings_endpoint(
    collector: Collector, upload: EdgeReadingsUpload, software_version: SoftwareVersion = None
) -> EdgeReadingsResult:
    """Stores the readings of points the plan still lists, and reports the rest as dropped. Sending
    the same batches again changes nothing, so the box retries until it gets this answer."""
    return await upload_readings(collector, software_version, upload)


@router.post(
    "/status",
    response_model=EdgeStatusResult,
    responses=_BOX_ERRORS,
    summary="Report how the box reads each device",
)
async def report_status_endpoint(
    collector: Collector, report: EdgeStatusReport, software_version: SoftwareVersion = None
) -> EdgeStatusResult:
    """Sent every minute, also while no device can be read (then there is nothing to upload). Each
    report replaces the last; devices the current plan no longer lists are dropped."""
    return await report_status(collector, software_version, report)
