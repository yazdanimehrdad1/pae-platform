"""edge-mux constants."""

# EDGE_CLOUD_URL hosts that may use plain http://: the machine itself and the dev stack's names
# (the box's token then never leaves the machine or the Docker network). Any other host needs
# https://, unless EDGE_ALLOW_PLAIN_HTTP=true.
CLOUD_URL_PLAIN_HTTP_HOSTS = frozenset(
    {"localhost", "127.0.0.1", "::1", "host.docker.internal", "web-plusdas"}
)
