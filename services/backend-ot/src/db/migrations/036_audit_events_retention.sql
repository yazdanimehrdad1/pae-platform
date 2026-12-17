-- Migration: 036_audit_events_retention
-- Audit events are kept 30 days: the audit_events_prune job deletes older ones daily, by occurred_at.

CREATE INDEX idx_audit_events_occurred_at ON audit_events (occurred_at);

COMMENT ON TABLE audit_events IS 'Who changed what through the API: every authenticated unsafe-method request, whatever its outcome. Never request bodies or tokens. Kept 30 days (deleted daily by the audit_events_prune job)';
