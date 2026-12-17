-- The auth event log, served in the standard AuditEvent shape (shared with backend-ot), keeps
-- the actor's role at the time and only 30 days of events (pruned daily by the service; the
-- prune's `occurred_at < cutoff` uses auth_events_occurred_at_idx from 013).

-- The actor's role when the event was recorded; NULL for no actor and for older rows.
ALTER TABLE auth_events ADD COLUMN actor_role TEXT;

COMMENT ON TABLE auth_events IS 'Who logged in, failed, logged out, and who changed which account (never secrets); kept 30 days, pruned daily';
