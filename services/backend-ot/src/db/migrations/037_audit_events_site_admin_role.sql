-- Migration: 037_audit_events_site_admin_role
-- intelli-gateway renamed the role that configures its granted sites from admin to site_admin
-- (same permissions). Rename it in the stored audit events too, so old and new rows read the same.

UPDATE audit_events SET roles = array_replace(roles, 'admin', 'site_admin')
WHERE 'admin' = ANY (roles);
