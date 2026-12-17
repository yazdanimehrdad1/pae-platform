"""Hosts a user may point backend-ot's outbound Modbus connections at (cloud links, edge muxes).

Refused: loopback, link-local (169.254.0.0/16 incl. the cloud metadata server, fe80::/10),
unspecified (0.0.0.0, ::), multicast and reserved addresses, and the names localhost (and its
sub-domains) and the metadata server's. Private RFC 1918 addresses stay allowed: real sites are
reached over VPN addresses. Names are not resolved here (an aggregator's DNS may change).
"""

import ipaddress
import socket

from constants.network import NETWORK_BLOCKED_HOST_NAMES

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address


def _literal_address(host: str) -> IPAddress | None:
    """The address a literal IP host means, including the short/decimal IPv4 forms a socket
    accepts (127.1, 2130706433, 0x7f.0.0.1); None for a name."""
    try:
        return ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(host))
    except (OSError, ValueError):
        return None


def _address_forbidden(address: IPAddress) -> bool:
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return (
        address.is_loopback
        or address.is_link_local
        or address.is_unspecified
        or address.is_multicast
        or address.is_reserved
    )


def is_forbidden_outbound_host(host: str) -> bool:
    """True when host is an address or name a site aggregator must never be (see module doc)."""
    name = host.strip().lower().rstrip(".")
    if not name:
        return True
    if name in NETWORK_BLOCKED_HOST_NAMES or name.endswith(".localhost"):
        return True
    address = _literal_address(name)
    return address is not None and _address_forbidden(address)
