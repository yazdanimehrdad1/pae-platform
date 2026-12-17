"""Where a live register stream may connect: only to a Modbus endpoint registered on its site.

A stream names its site and the host/port to read. The host/port must be one of the site's
(not deleted) devices, or the aggregator those devices read through (the cloud link or the global
aggregator for a cloud site, the edge mux's aggregator for an edge site). Anything else is refused,
so the stream can't be used to reach arbitrary hosts from the cloud.
"""

import db.cloud_links as cloud_links_db
import db.devices as devices_db
import db.edge_muxes as edge_muxes_db
import db.sites as sites_db
from config import settings
from schemas.internal_models import ModbusEndpoint
from utils.exceptions import ForbiddenError, NotFoundError


def _endpoint(host: str, port: int) -> ModbusEndpoint:
    return ModbusEndpoint(host=host.strip().lower(), port=port)


async def site_stream_endpoints(site_id: int) -> set[ModbusEndpoint]:
    """The endpoints a stream on this site may read (404 if the site doesn't exist)."""
    site = await sites_db.get_site_by_id(site_id)
    if site is None:
        raise NotFoundError(f"Site with id {site_id} not found")
    devices = await devices_db.get_all_devices(site_id)
    endpoints = {_endpoint(device.host, device.port) for device in devices}
    if not any(device.read_from_aggregator for device in devices):
        return endpoints
    if site.acquisition_mode == "edge":
        mux = await edge_muxes_db.get_edge_mux(site_id)
        if mux is not None and mux.aggregator_host is not None:
            endpoints.add(_endpoint(mux.aggregator_host, mux.aggregator_port))
        return endpoints
    link = await cloud_links_db.get_cloud_link(site_id)
    if link is not None:
        endpoints.add(_endpoint(link.aggregator_host, link.aggregator_port))
    else:
        endpoints.add(_endpoint(settings.modbus_host, settings.modbus_port))
    return endpoints


async def require_registered_endpoint(site_id: int, host: str, port: int) -> None:
    """403 unless host:port is a device (or its aggregator) registered on the site."""
    if _endpoint(host, port) not in await site_stream_endpoints(site_id):
        raise ForbiddenError(
            f"{host}:{port} is not a Modbus device registered on site {site_id}",
            {"site_id": site_id},
        )
