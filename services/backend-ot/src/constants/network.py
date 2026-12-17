"""Outbound addresses: which hosts a user may point backend-ot's Modbus connections at."""

# Host names refused for an aggregator address (lower case, no trailing dot): loopback and the
# cloud metadata server. Sub-domains of "localhost" are refused too.
NETWORK_BLOCKED_HOST_NAMES = frozenset({"localhost", "metadata.google.internal", "metadata"})
# The public message when an aggregator host is refused.
NETWORK_BLOCKED_HOST_MESSAGE = (
    "must not be a loopback, link-local, unspecified or multicast address, or a metadata host"
)
