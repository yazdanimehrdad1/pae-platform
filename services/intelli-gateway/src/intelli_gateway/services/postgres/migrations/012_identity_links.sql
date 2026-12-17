-- Migration: 012_identity_links
-- Where each account's identity comes from, so a later switch to an external identity provider
-- (Keycloak) can link its users to these rows without touching their data: today every account
-- is 'local' (this service's passwords) and external_subject is unused.

ALTER TABLE users ADD COLUMN idp TEXT NOT NULL DEFAULT 'local';
ALTER TABLE users ADD COLUMN external_subject TEXT;

CREATE UNIQUE INDEX users_idp_external_subject_idx
    ON users (idp, external_subject) WHERE external_subject IS NOT NULL;

COMMENT ON COLUMN users.idp IS 'Identity provider of the account: local (this service) for now';
COMMENT ON COLUMN users.external_subject IS 'The account''s subject at an external identity provider (unused while local)';
