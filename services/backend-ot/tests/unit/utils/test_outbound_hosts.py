"""is_forbidden_outbound_host and the aggregator hosts of cloud links and edge muxes.

Invariant guarded: a user can't point a Modbus connection at loopback, link-local (incl. the
metadata server), unspecified, multicast or reserved addresses, in any spelling a socket accepts,
nor at localhost or the metadata host names; private RFC 1918 and public addresses and ordinary
names stay allowed (real sites are reached over VPN addresses).
"""

import pytest
from pydantic import ValidationError

from schemas.api_models import CloudLinkUpsertRequest
from schemas.edge import EdgeMuxSettings
from utils.outbound_hosts import is_forbidden_outbound_host

FORBIDDEN = [
    "localhost", "LOCALHOST.", "foo.localhost", "metadata.google.internal", "metadata",
    "127.0.0.1", "127.1", "2130706433", "0x7f.0.0.1", "::1", "[::1]", "::ffff:127.0.0.1",
    "169.254.169.254", "169.254.0.1", "fe80::1", "0.0.0.0", "0", "::", "224.0.0.1", "ff02::1",
    "240.0.0.1", " ",
]
ALLOWED = [
    "10.8.0.12", "192.168.168.201", "172.16.0.5", "203.0.113.7", "8.8.8.8",
    "mock-modbus", "powerflow", "rtac.site.example.com", "2001:db8::1",
]


class TestIsForbiddenOutboundHost:
    @pytest.mark.parametrize("host", FORBIDDEN)
    def test_forbidden(self, host):
        assert is_forbidden_outbound_host(host) is True

    @pytest.mark.parametrize("host", ALLOWED)
    def test_allowed(self, host):
        assert is_forbidden_outbound_host(host) is False


class TestRequestModels:
    @pytest.mark.parametrize("host", ["127.0.0.1", "169.254.169.254", "localhost"])
    def test_a_cloud_link_refuses_a_forbidden_host(self, host):
        with pytest.raises(ValidationError):
            CloudLinkUpsertRequest(aggregator_host=host, link_type="vpn")

    @pytest.mark.parametrize("host", ["127.0.0.1", "169.254.169.254", "metadata.google.internal"])
    def test_an_edge_mux_refuses_a_forbidden_host(self, host):
        with pytest.raises(ValidationError):
            EdgeMuxSettings(name="box", aggregator_host=host)

    def test_private_hosts_are_accepted(self):
        assert CloudLinkUpsertRequest(aggregator_host="10.8.0.12", link_type="vpn").aggregator_host == "10.8.0.12"
        assert EdgeMuxSettings(name="box", aggregator_host="192.168.1.10").aggregator_host == "192.168.1.10"
        assert EdgeMuxSettings(name="box", aggregator_host=None).aggregator_host is None
