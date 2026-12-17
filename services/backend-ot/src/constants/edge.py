"""Fixed values of edge muxes (edge/, schemas/edge/)."""

from datetime import timedelta

# Every pairing token starts with this, so a token is recognisable as an edge mux's.
EDGE_TOKEN_PREFIX = "pae_edge_"

# A box's clock may run a little ahead; a reading further in the future than this means a wrong
# clock and is dropped (stored, it would sit on every chart's live edge).
EDGE_READINGS_MAX_FUTURE_SKEW = timedelta(minutes=5)

# Most batches in one readings upload, and most devices in one status report.
EDGE_READINGS_MAX_BATCHES_PER_UPLOAD = 500
EDGE_STATUS_MAX_DEVICES_PER_REPORT = 1000
# A box's last_used_at / last_used_ip are written at most this often, in seconds.
EDGE_LAST_USED_MIN_INTERVAL_SECONDS = 60
