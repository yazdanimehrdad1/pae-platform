"""Edge muxes: pairing a box with an edge-mode site (users), and what the box calls (token auth)."""

from datetime import UTC, datetime

import db.edge_muxes as edge_muxes_db
import db.sites as sites_db
from edge.device_status import sort_status_report
from edge.fingerprint import format_fingerprint
from edge.ingest import sort_upload, store_upload
from edge.poll_plan import build_poll_plan
from edge.tokens import hash_token, new_token
from helpers.sites import get_complete_site_data_with_points
from logger import get_logger
from schemas.edge import (
    EdgeFingerprintResponse,
    EdgeMuxResponse,
    EdgeMuxSettings,
    EdgeMuxTokenResponse,
    EdgePollPlan,
    EdgeReadingsResult,
    EdgeReadingsUpload,
    EdgeStatusReport,
    EdgeStatusResult,
)
from schemas.edge.internal import EdgeMux
from utils.exceptions import ConflictError, NotFoundError, UnauthorizedError

logger = get_logger(__name__)


async def _current_fingerprint(mux: EdgeMux) -> str:
    inputs = await edge_muxes_db.get_fingerprint_inputs(mux.site_id)
    return format_fingerprint(inputs.point_count, inputs.latest_update, mux.updated_at)


async def _to_response(mux: EdgeMux) -> EdgeMuxResponse:
    return EdgeMuxResponse(
        **mux.model_dump(),
        current_fingerprint=await _current_fingerprint(mux),
        devices=await edge_muxes_db.list_device_health(mux.site_id),
    )


async def _require_site(site_id: int) -> None:
    if await sites_db.get_site_by_id(site_id) is None:
        raise NotFoundError(f"Site with id {site_id} not found")


async def _require_mux(site_id: int) -> EdgeMux:
    await _require_site(site_id)
    mux = await edge_muxes_db.get_edge_mux(site_id)
    if mux is None:
        raise NotFoundError(f"Site {site_id} has no edge mux")
    return mux


# --- Users: pairing ---

async def list_edge_muxes() -> list[EdgeMuxResponse]:
    return [await _to_response(mux) for mux in await edge_muxes_db.list_edge_muxes()]


async def get_edge_mux(site_id: int) -> EdgeMuxResponse:
    return await _to_response(await _require_mux(site_id))


async def pair_edge_mux(site_id: int, settings: EdgeMuxSettings) -> EdgeMuxTokenResponse:
    """Pair a box with an edge-mode site. 409 if the site is in cloud mode or already has a box."""
    site = await sites_db.get_site_by_id(site_id)
    if site is None:
        raise NotFoundError(f"Site with id {site_id} not found")
    if site.acquisition_mode != "edge":
        raise ConflictError(f"Site {site_id} is in {site.acquisition_mode} mode: set it to edge before pairing a box")
    if await edge_muxes_db.get_edge_mux(site_id) is not None:
        raise ConflictError(f"Site {site_id} already has an edge mux: replace its token or unpair it")
    token = new_token()
    mux = await edge_muxes_db.create_edge_mux(site_id, settings, token)
    return EdgeMuxTokenResponse(mux=await _to_response(mux), token=token.token)


async def update_edge_mux(site_id: int, settings: EdgeMuxSettings) -> EdgeMuxResponse:
    await _require_mux(site_id)
    mux = await edge_muxes_db.update_edge_mux_settings(site_id, settings)
    if mux is None:
        raise NotFoundError(f"Site {site_id} has no edge mux")
    return await _to_response(mux)


async def replace_edge_mux_token(site_id: int) -> EdgeMuxTokenResponse:
    """A new token for the site's box; the old one stops working at once."""
    await _require_mux(site_id)
    token = new_token()
    mux = await edge_muxes_db.replace_edge_mux_token(site_id, token)
    if mux is None:
        raise NotFoundError(f"Site {site_id} has no edge mux")
    return EdgeMuxTokenResponse(mux=await _to_response(mux), token=token.token)


async def unpair_edge_mux(site_id: int) -> EdgeMuxResponse:
    response = await get_edge_mux(site_id)
    if await edge_muxes_db.delete_edge_mux(site_id) is None:
        raise NotFoundError(f"Site {site_id} has no edge mux")
    return response


async def get_edge_mux_poll_plan(site_id: int) -> EdgePollPlan:
    """The plan the site's box is meant to read now. While the box reports the current fingerprint,
    this is exactly the list it holds."""
    return await _current_plan(await _require_mux(site_id))


# --- The box: token auth ---

def _reject_token(reason: str, client_ip: str | None, message: str) -> UnauthorizedError:
    """Log the refusal (event edge_token_rejected, the caller's address, never the token)."""
    logger.warning(
        f"edge_token_rejected reason={reason} client_ip={client_ip}",
        extra={"event": "edge_token_rejected", "reason": reason, "client_ip": client_ip},
    )
    return UnauthorizedError(message)


async def authenticate_edge_mux(token: str | None, client_ip: str | None = None) -> EdgeMux:
    """The box this token belongs to. 401 for a missing or unknown token; 409 if its site isn't in
    edge mode. An accepted token notes when and from where it was used (at most once a minute)."""
    if not token:
        raise _reject_token(
            "missing", client_ip, "Missing edge mux token (Authorization: Bearer <token>)"
        )
    mux = await edge_muxes_db.find_edge_mux_by_token_hash(hash_token(token))
    if mux is None:
        raise _reject_token("unknown", client_ip, "Unknown edge mux token")
    site = await sites_db.get_site_by_id(mux.site_id)
    if site is None:
        raise UnauthorizedError("The site this box was paired with no longer exists")
    if site.acquisition_mode != "edge":
        raise ConflictError(f"Site {mux.site_id} is in {site.acquisition_mode} mode: the cloud polls it, not a box")
    await edge_muxes_db.record_token_use(mux.site_id, client_ip)
    return mux


async def _current_plan(mux: EdgeMux) -> EdgePollPlan:
    """The fingerprint is read before the plan, so a change made in between makes the plan newer than
    its fingerprint, never older: the box's next check then fetches it again."""
    fingerprint = await _current_fingerprint(mux)
    site = await get_complete_site_data_with_points(mux.site_id)
    if site is None:
        raise NotFoundError(f"Site with id {mux.site_id} not found")
    return build_poll_plan(
        mux.site_id, fingerprint, site.devices, mux.aggregator_host, mux.aggregator_port
    )


async def get_poll_plan(mux: EdgeMux, software_version: str | None) -> EdgePollPlan:
    plan = await _current_plan(mux)
    await edge_muxes_db.record_contact(mux.site_id, datetime.now(UTC), software_version, plan.fingerprint)
    return plan


async def get_fingerprint(
    mux: EdgeMux, software_version: str | None, box_fingerprint: str | None
) -> EdgeFingerprintResponse:
    fingerprint = await _current_fingerprint(mux)
    await edge_muxes_db.record_contact(mux.site_id, datetime.now(UTC), software_version, box_fingerprint)
    return EdgeFingerprintResponse(fingerprint=fingerprint)


async def upload_readings(
    mux: EdgeMux, software_version: str | None, upload: EdgeReadingsUpload
) -> EdgeReadingsResult:
    """Store what the current plan still lists; report what was dropped and the current fingerprint."""
    now = datetime.now(UTC)
    plan = await _current_plan(mux)
    result = await store_upload(sort_upload(mux.site_id, plan, upload, now), plan.fingerprint)
    await edge_muxes_db.record_contact(
        mux.site_id, now, software_version, upload.fingerprint, upload.queue_depth, result.latest_timestamp
    )
    return result


async def report_status(
    mux: EdgeMux, software_version: str | None, report: EdgeStatusReport
) -> EdgeStatusResult:
    """Keep how the box reads each device the current plan lists; drop the rest."""
    now = datetime.now(UTC)
    plan = await _current_plan(mux)
    sorted_status = sort_status_report(plan, report)
    await edge_muxes_db.replace_device_status(mux.site_id, sorted_status.devices, now)
    await edge_muxes_db.record_contact(
        mux.site_id, now, software_version, report.fingerprint, report.queue_depth
    )
    return EdgeStatusResult(rejected_device_ids=sorted_status.rejected_device_ids, fingerprint=plan.fingerprint)
