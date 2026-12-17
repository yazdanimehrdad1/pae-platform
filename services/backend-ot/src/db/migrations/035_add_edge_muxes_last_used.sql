-- Migration: 035_add_edge_muxes_last_used
-- When and from where a box's token was last used (written at most once a minute per box).

ALTER TABLE edge_muxes ADD COLUMN last_used_at TIMESTAMPTZ;
ALTER TABLE edge_muxes ADD COLUMN last_used_ip VARCHAR(64);

COMMENT ON COLUMN edge_muxes.last_used_at IS 'When the box''s token was last accepted (updated at most once a minute)';
COMMENT ON COLUMN edge_muxes.last_used_ip IS 'The address the box last called from (X-Real-IP, else the peer)';
