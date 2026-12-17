-- Migration: 013_roles_sites_mfa
-- Roles super_admin | admin | engineer (monitor is gone), the sites each account works on,
-- a second factor (TOTP), where each session was opened from, and the auth event log.
--
-- Existing accounts keep what they could do: admins become super admins (they managed every
-- site and every account), monitors become engineers, and every non-super-admin keeps access to
-- every site (all_sites) until a super admin narrows it.

ALTER TABLE users DROP CONSTRAINT users_role_check;
UPDATE users SET role = 'super_admin' WHERE role = 'admin';
UPDATE users SET role = 'engineer' WHERE role = 'monitor';
ALTER TABLE users ADD CONSTRAINT users_role_check
    CHECK (role IN ('super_admin', 'admin', 'engineer'));

ALTER TABLE users ADD COLUMN all_sites BOOLEAN NOT NULL DEFAULT false;
UPDATE users SET all_sites = true WHERE role <> 'super_admin';

-- The sites an account without all_sites works on (backend-ot's site ids).
CREATE TABLE user_site_grants (
    user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    site_id BIGINT NOT NULL CHECK (site_id > 0),
    PRIMARY KEY (user_id, site_id)
);

-- TOTP (RFC 6238): the base32 secret once confirmed, the one being set up, and the last
-- accepted time step (a code is never accepted twice).
ALTER TABLE users ADD COLUMN totp_secret TEXT;
ALTER TABLE users ADD COLUMN totp_pending_secret TEXT;
ALTER TABLE users ADD COLUMN totp_last_step BIGINT;

ALTER TABLE user_sessions ADD COLUMN user_agent TEXT NOT NULL DEFAULT '';
ALTER TABLE user_sessions ADD COLUMN client_ip TEXT NOT NULL DEFAULT '';

-- Logins, logouts, account changes and second-factor changes. Kept indefinitely.
CREATE TABLE auth_events (
    id BIGSERIAL PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL,
    action TEXT NOT NULL,
    -- No foreign keys: the log keeps who it was even after an account is deleted.
    actor_user_id BIGINT,
    target_user_id BIGINT,
    detail TEXT NOT NULL DEFAULT '',
    client_ip TEXT NOT NULL DEFAULT ''
);

CREATE INDEX auth_events_occurred_at_idx ON auth_events (occurred_at DESC, id DESC);

COMMENT ON TABLE user_site_grants IS 'Sites an account works on (when users.all_sites is false; super admins see every site)';
COMMENT ON TABLE auth_events IS 'Who logged in, failed, logged out, and who changed which account (never secrets); kept indefinitely';
