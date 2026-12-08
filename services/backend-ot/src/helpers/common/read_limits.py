"""Limits of the readings endpoints that other modules (dashboard panels) reuse. No imports, so the
schemas can use them without pulling in the read layer."""

# Most readings per point a raw read returns (the timeseries `limit` query parameter).
MAX_READINGS_PER_POINT = 10000
