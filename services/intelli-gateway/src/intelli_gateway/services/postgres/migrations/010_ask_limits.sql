-- Migration: 010_ask_limits
-- Per-user limits on asking the AI, shared by every instance of the service. ask_events has one
-- row per ask that reached Claude (failed ones too), so the hourly quota counts it; it is kept as
-- a usage log. ask_leases holds each user's running ask: one at a time; a lease left by a crashed
-- instance expires on its own.

CREATE TABLE ask_events (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    site_id INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX ask_events_user_idx ON ask_events (user_id, created_at);

CREATE TABLE ask_leases (
    user_id BIGINT PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
    token TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
