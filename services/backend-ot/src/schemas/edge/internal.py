"""Edge module models used inside backend-ot only (not in the API)."""

from datetime import datetime

from pydantic import BaseModel


class NewToken(BaseModel):
    """A fresh box token, its stored hash, and the first characters the UI shows."""

    token: str
    token_hash: str
    token_prefix: str


class EdgeMux(BaseModel):
    """A stored pairing, without its token hash."""

    site_id: int
    name: str
    token_prefix: str
    aggregator_host: str | None
    aggregator_port: int
    last_seen_at: datetime | None
    software_version: str | None
    last_fingerprint: str | None
    queue_depth: int | None
    last_reading_at: datetime | None
    last_used_at: datetime | None
    last_used_ip: str | None
    created_at: datetime
    updated_at: datetime


class FingerprintInputs(BaseModel):
    """What the fingerprint is computed from: the plan's NATIVE points and their newest change."""

    point_count: int
    latest_update: datetime | None
