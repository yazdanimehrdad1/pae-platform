"""Fixed values of the live raw-register stream (helpers/live_stream_raw_registers/)."""

# How many past reads of a stream session Redis keeps (the newest ones).
LIVE_STREAM_HISTORY_MAX_ENTRIES = 10

# How long a stream session's history stays in Redis after its last write: 1 hour, so it can still
# be read after the stream ends.
LIVE_STREAM_SESSION_TTL_SECONDS = 3600
