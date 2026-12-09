"""Cloud links: how the cloud poller reaches each cloud-mode site's aggregator."""

import db.cloud_links as cloud_links_db
import db.sites as sites_db
from schemas.api_models import CloudLinkResponse, CloudLinkUpsertRequest
from utils.exceptions import NotFoundError


async def _require_site(site_id: int) -> None:
    if await sites_db.get_site_by_id(site_id) is None:
        raise NotFoundError(f"Site with id {site_id} not found")


async def get_cloud_link(site_id: int) -> CloudLinkResponse:
    """The site's link (404 if the site is missing or has none: then it uses the default aggregator)."""
    await _require_site(site_id)
    link = await cloud_links_db.get_cloud_link(site_id)
    if link is None:
        raise NotFoundError(f"Site {site_id} has no cloud link; it uses the default aggregator")
    return link


async def put_cloud_link(site_id: int, request: CloudLinkUpsertRequest) -> CloudLinkResponse:
    """Create or replace the site's link. Allowed in either mode: an edge site keeps it, unused."""
    await _require_site(site_id)
    return await cloud_links_db.upsert_cloud_link(site_id, request)


async def delete_cloud_link(site_id: int) -> CloudLinkResponse:
    """Delete the site's link (it goes back to the default aggregator); returns the deleted link."""
    await _require_site(site_id)
    link = await cloud_links_db.delete_cloud_link(site_id)
    if link is None:
        raise NotFoundError(f"Site {site_id} has no cloud link")
    return link
