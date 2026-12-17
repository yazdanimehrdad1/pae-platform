-- Migration: 034_create_audit_events
-- The audit log: one row per authenticated change request (POST/PUT/PATCH/DELETE) to the API, kept forever.

CREATE TABLE audit_events (
    id BIGSERIAL CONSTRAINT audit_events_pkey PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    subject VARCHAR(255) NOT NULL,
    roles TEXT[] NOT NULL DEFAULT '{}',
    method VARCHAR(10) NOT NULL,
    route VARCHAR(255) NOT NULL,
    path_params JSONB NOT NULL DEFAULT '{}'::jsonb,
    site_id INTEGER,
    status_code SMALLINT NOT NULL,
    client_ip VARCHAR(64)
);

CREATE INDEX idx_audit_events_site_id_id ON audit_events (site_id, id DESC);

COMMENT ON TABLE audit_events IS 'Who changed what through the API: every authenticated unsafe-method request, whatever its outcome. Never request bodies or tokens. Kept forever';
COMMENT ON COLUMN audit_events.subject IS 'The token''s sub: a user id, or a service account';
COMMENT ON COLUMN audit_events.roles IS 'The token''s roles at the time';
COMMENT ON COLUMN audit_events.route IS 'The route template, e.g. /api/devices/site/{site_id}/devices/{device_id}';
COMMENT ON COLUMN audit_events.path_params IS 'The route''s path parameters, e.g. {"site_id": "1001"}';
COMMENT ON COLUMN audit_events.site_id IS 'The site the request was about; NULL when none (no FK: kept after the site is deleted)';
COMMENT ON COLUMN audit_events.status_code IS 'The HTTP status answered (4xx/5xx included)';
COMMENT ON COLUMN audit_events.client_ip IS 'X-Real-IP (nginx), else the peer address';
