-- Migration: 015_site_admin_role
-- The role that configures its granted sites is now named site_admin (was admin), so it can't be
-- mistaken for super_admin. Same permissions; only the name changes. The auth event log's
-- actor_role (kept 30 days) is renamed too, so old and new events read the same.

ALTER TABLE users DROP CONSTRAINT users_role_check;
UPDATE users SET role = 'site_admin' WHERE role = 'admin';
ALTER TABLE users ADD CONSTRAINT users_role_check
    CHECK (role IN ('super_admin', 'site_admin', 'engineer'));

UPDATE auth_events SET actor_role = 'site_admin' WHERE actor_role = 'admin';
