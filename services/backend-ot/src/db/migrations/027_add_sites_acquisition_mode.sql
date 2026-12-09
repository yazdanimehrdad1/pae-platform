-- Migration: 027_add_sites_acquisition_mode
-- Where a site's readings come from, chosen at onboarding: backend-ot's cloud poller or an edge collector on site.

ALTER TABLE sites ADD COLUMN acquisition_mode VARCHAR(16) NOT NULL DEFAULT 'cloud';

ALTER TABLE sites ADD CONSTRAINT ck_sites_acquisition_mode CHECK (acquisition_mode IN ('cloud', 'edge'));

COMMENT ON COLUMN sites.acquisition_mode IS 'Where the site''s readings come from: cloud (backend-ot polls the site) or edge (an edge collector on site pushes them; the cloud poller skips the site)';
