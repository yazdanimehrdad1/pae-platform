-- Migration: 031_create_edge_device_status
-- What an edge collector last reported about reading each device of its plan: ok, partial or failing.

CREATE TABLE edge_device_status (
    device_id INTEGER NOT NULL
        CONSTRAINT edge_device_status_pkey PRIMARY KEY
        CONSTRAINT fk_edge_device_status_device REFERENCES devices (device_id) ON DELETE CASCADE,
    site_id INTEGER NOT NULL
        CONSTRAINT fk_edge_device_status_collector REFERENCES edge_collectors (site_id) ON DELETE CASCADE,
    state VARCHAR(16) NOT NULL
        CONSTRAINT ck_edge_device_status_state CHECK (state IN ('ok', 'partial', 'failing')),
    checked_at TIMESTAMPTZ NOT NULL,
    last_ok_at TIMESTAMPTZ,
    error VARCHAR(500),
    reported_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_edge_device_status_site_id ON edge_device_status (site_id);

COMMENT ON TABLE edge_device_status IS 'Per device, how the site''s edge collector last read it; replaced whole by each status report, deleted on unpairing';
COMMENT ON COLUMN edge_device_status.device_id IS 'A device in the box''s poll plan';
COMMENT ON COLUMN edge_device_status.site_id IS 'The pairing (edge_collectors.site_id) that reported it';
COMMENT ON COLUMN edge_device_status.state IS 'ok = every scan range read; partial = some failed; failing = none read';
COMMENT ON COLUMN edge_device_status.checked_at IS 'When the box last tried to read the device (its clock)';
COMMENT ON COLUMN edge_device_status.last_ok_at IS 'When the box last read the device completely; NULL = not since it started';
COMMENT ON COLUMN edge_device_status.error IS 'The latest read error, when the last read was not ok';
COMMENT ON COLUMN edge_device_status.reported_at IS 'When backend-ot received the report';
