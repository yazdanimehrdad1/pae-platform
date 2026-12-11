-- Migration: 028_create_cloud_poll_links
-- How the cloud poller reaches a cloud-mode site's aggregator. Kept apart from sites: onboarding only picks the mode.

CREATE TABLE cloud_poll_links (
    site_id INTEGER NOT NULL
        CONSTRAINT cloud_poll_links_pkey PRIMARY KEY
        CONSTRAINT fk_cloud_poll_links_site REFERENCES sites (id) ON DELETE CASCADE,
    aggregator_host VARCHAR(255) NOT NULL
        CONSTRAINT ck_cloud_poll_links_host_not_blank CHECK (btrim(aggregator_host) <> ''),
    aggregator_port INTEGER NOT NULL
        CONSTRAINT ck_cloud_poll_links_port_range CHECK (aggregator_port BETWEEN 1 AND 65535),
    link_type VARCHAR(16) NOT NULL
        CONSTRAINT ck_cloud_poll_links_link_type CHECK (link_type IN ('vpn', 'allow_list')),
    allow_list_risk_accepted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_cloud_poll_links_allow_list_accepted
        CHECK (link_type <> 'allow_list' OR allow_list_risk_accepted)
);

COMMENT ON TABLE cloud_poll_links IS 'Per-site aggregator address for the cloud poller; a site without a row uses AGGREGATOR_MODBUS_HOST/PORT';
COMMENT ON COLUMN cloud_poll_links.site_id IS 'The site; deleting the site deletes its link';
COMMENT ON COLUMN cloud_poll_links.aggregator_host IS 'Host or IP the cloud reaches the site aggregator at (over the VPN, or the site''s allow-listed public address)';
COMMENT ON COLUMN cloud_poll_links.aggregator_port IS 'Modbus TCP port of the site aggregator';
COMMENT ON COLUMN cloud_poll_links.link_type IS 'vpn: Modbus runs inside a VPN; allow_list: plain Modbus over the internet to an address that allows only the cloud''s egress IP';
COMMENT ON COLUMN cloud_poll_links.allow_list_risk_accepted IS 'The client accepted unencrypted Modbus over the internet (required for allow_list)';
COMMENT ON COLUMN cloud_poll_links.created_at IS 'When the link was first saved';
COMMENT ON COLUMN cloud_poll_links.updated_at IS 'When the link was last saved';
