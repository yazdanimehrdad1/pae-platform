-- Migration: 030_create_edge_collectors
-- The edge collector paired with an edge-mode site: the box's token (hashed) and what it last reported.
-- Kept apart from sites and devices: onboarding only picks the mode.

CREATE TABLE edge_collectors (
    site_id INTEGER NOT NULL
        CONSTRAINT edge_collectors_pkey PRIMARY KEY
        CONSTRAINT fk_edge_collectors_site REFERENCES sites (id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL
        CONSTRAINT ck_edge_collectors_name_not_blank CHECK (btrim(name) <> ''),
    token_hash CHAR(64) NOT NULL
        CONSTRAINT uq_edge_collectors_token_hash UNIQUE,
    token_prefix VARCHAR(16) NOT NULL,
    aggregator_host VARCHAR(255)
        CONSTRAINT ck_edge_collectors_aggregator_host_not_blank CHECK (btrim(aggregator_host) <> ''),
    aggregator_port INTEGER NOT NULL DEFAULT 502
        CONSTRAINT ck_edge_collectors_aggregator_port_range CHECK (aggregator_port BETWEEN 1 AND 65535),
    last_seen_at TIMESTAMPTZ,
    software_version VARCHAR(64),
    last_fingerprint VARCHAR(64),
    queue_depth INTEGER
        CONSTRAINT ck_edge_collectors_queue_depth CHECK (queue_depth >= 0),
    last_reading_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE edge_collectors IS 'The edge collector paired with an edge-mode site (one per site); the box authenticates with its token';
COMMENT ON COLUMN edge_collectors.site_id IS 'The site; deleting the site deletes the pairing';
COMMENT ON COLUMN edge_collectors.name IS 'A label for the box, e.g. its serial number';
COMMENT ON COLUMN edge_collectors.token_hash IS 'SHA-256 (hex) of the box token; the token itself is shown once and never stored';
COMMENT ON COLUMN edge_collectors.token_prefix IS 'The first characters of the token, to recognise it in the UI';
COMMENT ON COLUMN edge_collectors.aggregator_host IS 'The site aggregator''s address on the site network, for devices that read from the aggregator; NULL = those devices use their own host';
COMMENT ON COLUMN edge_collectors.aggregator_port IS 'Modbus TCP port of the site aggregator';
COMMENT ON COLUMN edge_collectors.last_seen_at IS 'When the box last called the cloud';
COMMENT ON COLUMN edge_collectors.software_version IS 'The edge collector version the box last reported';
COMMENT ON COLUMN edge_collectors.last_fingerprint IS 'The poll plan fingerprint the box last reported working with';
COMMENT ON COLUMN edge_collectors.queue_depth IS 'Batches waiting in the box''s queue, as last reported';
COMMENT ON COLUMN edge_collectors.last_reading_at IS 'Source time of the newest reading the box has delivered';
COMMENT ON COLUMN edge_collectors.created_at IS 'When the box was paired';
COMMENT ON COLUMN edge_collectors.updated_at IS 'When the pairing settings (name, aggregator, token) last changed; part of the poll plan fingerprint';
