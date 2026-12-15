-- Migration: 033_rename_edge_collectors_to_edge_muxes
-- The box at an edge-mode site is now the edge mux (it will also take setpoints, not only collect).
-- Renames the table and its constraints (each renames its index too); the data and the tokens stay.

ALTER TABLE edge_collectors RENAME TO edge_muxes;

ALTER TABLE edge_muxes RENAME CONSTRAINT edge_collectors_pkey TO edge_muxes_pkey;
ALTER TABLE edge_muxes RENAME CONSTRAINT fk_edge_collectors_site TO fk_edge_muxes_site;
ALTER TABLE edge_muxes RENAME CONSTRAINT ck_edge_collectors_name_not_blank TO ck_edge_muxes_name_not_blank;
ALTER TABLE edge_muxes RENAME CONSTRAINT uq_edge_collectors_token_hash TO uq_edge_muxes_token_hash;
ALTER TABLE edge_muxes RENAME CONSTRAINT ck_edge_collectors_aggregator_host_not_blank
    TO ck_edge_muxes_aggregator_host_not_blank;
ALTER TABLE edge_muxes RENAME CONSTRAINT ck_edge_collectors_aggregator_port_range
    TO ck_edge_muxes_aggregator_port_range;
ALTER TABLE edge_muxes RENAME CONSTRAINT ck_edge_collectors_queue_depth TO ck_edge_muxes_queue_depth;

ALTER TABLE edge_device_status RENAME CONSTRAINT fk_edge_device_status_collector TO fk_edge_device_status_mux;

COMMENT ON TABLE edge_muxes IS 'The edge mux paired with an edge-mode site (one per site); the box authenticates with its token';
COMMENT ON COLUMN edge_muxes.software_version IS 'The edge mux version the box last reported';
COMMENT ON TABLE edge_device_status IS 'Per device, how the site''s edge mux last read it; replaced whole by each status report, deleted on unpairing';
COMMENT ON COLUMN edge_device_status.site_id IS 'The pairing (edge_muxes.site_id) that reported it';
