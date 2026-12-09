"""Edge collectors: pairing a box with an edge-mode site (users), and what the box calls (token auth)."""

from datetime import UTC, datetime

import db.edge_collectors as edge_collectors_db
import db.sites as sites_db
from edge.fingerprint import format_fingerprint
from edge.ingest import sort_upload, store_upload
from edge.poll_plan import build_poll_plan
from edge.tokens import hash_token, new_token
from helpers.sites import get_complete_site_data_with_points
from schemas.edge import (
    EdgeCollectorResponse,
    EdgeCollectorSettings,
    EdgeCollectorTokenResponse,
    EdgeFingerprintResponse,
    EdgePollPlan,
    EdgeReadingsResult,
    EdgeReadingsUpload,
)
from schemas.edge.internal import EdgeCollector
from utils.exceptions import ConflictError, NotFoundError, UnauthorizedError


async def _current_fingerprint(collector: EdgeCollector) -> str:
    inputs = await edge_collectors_db.get_fingerprint_inputs(collector.site_id)
    return format_fingerprint(inputs.point_count, inputs.latest_update, collector.updated_at)


async def _to_response(collector: EdgeCollector) -> EdgeCollectorResponse:
    return EdgeCollectorResponse(
        **collector.model_dump(), current_fingerprint=await _current_fingerprint(collector)
    )


async def _require_site(site_id: int) -> None:
    if await sites_db.get_site_by_id(site_id) is None:
        raise NotFoundError(f"Site with id {site_id} not found")


async def _require_collector(site_id: int) -> EdgeCollector:
    await _require_site(site_id)
    collector = await edge_collectors_db.get_edge_collector(site_id)
    if collector is None:
        raise NotFoundError(f"Site {site_id} has no edge collector")
    return collector


# --- Users: pairing ---

async def list_edge_collectors() -> list[EdgeCollectorResponse]:
    return [await _to_response(collector) for collector in await edge_collectors_db.list_edge_collectors()]


async def get_edge_collector(site_id: int) -> EdgeCollectorResponse:
    return await _to_response(await _require_collector(site_id))


async def pair_edge_collector(site_id: int, settings: EdgeCollectorSettings) -> EdgeCollectorTokenResponse:
    """Pair a box with an edge-mode site. 409 if the site is in cloud mode or already has a box."""
    site = await sites_db.get_site_by_id(site_id)
    if site is None:
        raise NotFoundError(f"Site with id {site_id} not found")
    if site.acquisition_mode != "edge":
        raise ConflictError(f"Site {site_id} is in {site.acquisition_mode} mode: set it to edge before pairing a box")
    if await edge_collectors_db.get_edge_collector(site_id) is not None:
        raise ConflictError(f"Site {site_id} already has an edge collector: replace its token or unpair it")
    token = new_token()
    collector = await edge_collectors_db.create_edge_collector(site_id, settings, token)
    return EdgeCollectorTokenResponse(collector=await _to_response(collector), token=token.token)


async def update_edge_collector(site_id: int, settings: EdgeCollectorSettings) -> EdgeCollectorResponse:
    await _require_collector(site_id)
    collector = await edge_collectors_db.update_edge_collector_settings(site_id, settings)
    if collector is None:
        raise NotFoundError(f"Site {site_id} has no edge collector")
    return await _to_response(collector)


async def replace_edge_collector_token(site_id: int) -> EdgeCollectorTokenResponse:
    """A new token for the site's box; the old one stops working at once."""
    await _require_collector(site_id)
    token = new_token()
    collector = await edge_collectors_db.replace_edge_collector_token(site_id, token)
    if collector is None:
        raise NotFoundError(f"Site {site_id} has no edge collector")
    return EdgeCollectorTokenResponse(collector=await _to_response(collector), token=token.token)


async def unpair_edge_collector(site_id: int) -> EdgeCollectorResponse:
    await _require_site(site_id)
    collector = await edge_collectors_db.delete_edge_collector(site_id)
    if collector is None:
        raise NotFoundError(f"Site {site_id} has no edge collector")
    return await _to_response(collector)


# --- The box: token auth ---

async def authenticate_edge_collector(token: str | None) -> EdgeCollector:
    """The box this token belongs to. 401 for a missing or unknown token; 409 if its site isn't in edge mode."""
    if not token:
        raise UnauthorizedError("Missing edge collector token (Authorization: Bearer <token>)")
    collector = await edge_collectors_db.find_edge_collector_by_token_hash(hash_token(token))
    if collector is None:
        raise UnauthorizedError("Unknown edge collector token")
    site = await sites_db.get_site_by_id(collector.site_id)
    if site is None:
        raise UnauthorizedError("The site this box was paired with no longer exists")
    if site.acquisition_mode != "edge":
        raise ConflictError(f"Site {collector.site_id} is in {site.acquisition_mode} mode: the cloud polls it, not a box")
    return collector


async def _current_plan(collector: EdgeCollector) -> EdgePollPlan:
    """The fingerprint is read before the plan, so a change made in between makes the plan newer than
    its fingerprint, never older: the box's next check then fetches it again."""
    fingerprint = await _current_fingerprint(collector)
    site = await get_complete_site_data_with_points(collector.site_id)
    if site is None:
        raise NotFoundError(f"Site with id {collector.site_id} not found")
    return build_poll_plan(
        collector.site_id, fingerprint, site.devices, collector.aggregator_host, collector.aggregator_port
    )


async def get_poll_plan(collector: EdgeCollector, software_version: str | None) -> EdgePollPlan:
    plan = await _current_plan(collector)
    await edge_collectors_db.record_contact(collector.site_id, datetime.now(UTC), software_version, plan.fingerprint)
    return plan


async def get_fingerprint(
    collector: EdgeCollector, software_version: str | None, box_fingerprint: str | None
) -> EdgeFingerprintResponse:
    fingerprint = await _current_fingerprint(collector)
    await edge_collectors_db.record_contact(collector.site_id, datetime.now(UTC), software_version, box_fingerprint)
    return EdgeFingerprintResponse(fingerprint=fingerprint)


async def upload_readings(
    collector: EdgeCollector, software_version: str | None, upload: EdgeReadingsUpload
) -> EdgeReadingsResult:
    """Store what the current plan still lists; report what was dropped and the current fingerprint."""
    now = datetime.now(UTC)
    plan = await _current_plan(collector)
    result = await store_upload(sort_upload(collector.site_id, plan, upload, now), plan.fingerprint)
    await edge_collectors_db.record_contact(
        collector.site_id, now, software_version, upload.fingerprint, upload.queue_depth, result.latest_timestamp
    )
    return result
