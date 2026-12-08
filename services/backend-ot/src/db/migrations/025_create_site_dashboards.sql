-- Migration: 025_create_site_dashboards
-- Site dashboards: panels (charts, stats, tables) an engineer arranges on a site's page in the UI,
-- stored per site and edited through /api/site-dashboards.

CREATE TABLE site_dashboards (
    id SERIAL CONSTRAINT site_dashboards_pkey PRIMARY KEY,
    site_id INTEGER NOT NULL
        CONSTRAINT fk_site_dashboards_site_id REFERENCES sites (id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL DEFAULT 0,
    definition JSONB NOT NULL
        CONSTRAINT ck_site_dashboards_definition_object CHECK (jsonb_typeof(definition) = 'object'),
    version INTEGER NOT NULL DEFAULT 1
        CONSTRAINT ck_site_dashboards_version_positive CHECK (version >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_site_dashboards_site_name ON site_dashboards (site_id, lower(name));
CREATE INDEX idx_site_dashboards_site_position ON site_dashboards (site_id, position);

COMMENT ON TABLE site_dashboards IS 'Dashboards of a site: a DashboardDefinition (time range + panels) with a name, shown on the site page';
COMMENT ON COLUMN site_dashboards.name IS 'Unique per site, ignoring case';
COMMENT ON COLUMN site_dashboards.position IS 'Order of the site''s dashboards (tabs), lowest first';
COMMENT ON COLUMN site_dashboards.definition IS 'DashboardDefinition JSON (schemas/dashboards/definition.py)';
COMMENT ON COLUMN site_dashboards.version IS 'Starts at 1; incremented on every save, which must name the version it replaces (optimistic locking)';
