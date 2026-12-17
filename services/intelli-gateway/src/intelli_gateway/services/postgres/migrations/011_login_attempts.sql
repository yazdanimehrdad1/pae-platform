-- Migration: 011_login_attempts
-- Login attempts, for the brute-force limits (services/postgres/login_limiter.py): one row per
-- attempt within the window; a successful login deletes its account's rows, and rows older than
-- the window are pruned as new attempts arrive. account_key is the SHA-256 of the email typed
-- (known or not), so the typed text, which is sometimes a password, is never stored.

CREATE TABLE login_attempts (
    id BIGSERIAL PRIMARY KEY,
    account_key TEXT NOT NULL,
    client_ip TEXT NOT NULL,
    attempted_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX login_attempts_account_idx ON login_attempts (account_key, attempted_at);
CREATE INDEX login_attempts_ip_idx ON login_attempts (client_ip, attempted_at);
CREATE INDEX login_attempts_time_idx ON login_attempts (attempted_at);
