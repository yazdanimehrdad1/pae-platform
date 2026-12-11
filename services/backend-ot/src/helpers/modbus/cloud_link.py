"""Apply a site's cloud link to its devices before the cloud poller reads them."""

from typing import TypeVar

from schemas.api_models import CloudLinkResponse, DeviceListItem

DeviceT = TypeVar("DeviceT", bound=DeviceListItem)


def route_through_cloud_link(devices: list[DeviceT], link: CloudLinkResponse | None) -> list[DeviceT]:
    """The devices as the poller should read them.

    Without a link, nothing changes: aggregator devices use the global AGGREGATOR_MODBUS_HOST/PORT.
    With one, each aggregator device is read at the link's address instead, with the global timeout
    (the timeout belongs to the aggregator). Devices read directly keep their own address.
    """
    if link is None:
        return devices
    return [
        device.model_copy(
            update={
                "host": link.aggregator_host,
                "port": link.aggregator_port,
                "read_from_aggregator": False,
                "timeout": None,
            }
        )
        if device.read_from_aggregator
        else device
        for device in devices
    ]
