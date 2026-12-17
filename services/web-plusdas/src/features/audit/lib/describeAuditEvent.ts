import type { AuditEvent } from '@/api/types/auditEvents';

// The services whose audit logs the page merges (AuditEvent.source).
export const AUDIT_SOURCE_LABELS: Record<string, string> = {
  'backend-ot': 'Site data',
  'intelli-gateway': 'Accounts & sign-in',
};

// What happened. backend-ot: create / update / delete; intelli-gateway: its account actions.
const AUDIT_ACTION_LABELS: Record<string, string> = {
  create: 'Created / ran',
  update: 'Changed',
  delete: 'Deleted',
  login: 'Logged in',
  login_failed: 'Login failed',
  login_refused: 'Login refused (too many attempts)',
  logout: 'Logged out',
  user_created: 'Account added',
  user_updated: 'Account changed',
  user_disabled: 'Account disabled',
  user_enabled: 'Account enabled',
  password_reset: 'Password reset',
  password_changed: 'Password changed',
  site_access_changed: 'Sites changed',
  mfa_enabled: 'Two-factor sign-in on',
  mfa_disabled: 'Two-factor sign-in off',
  mfa_reset: 'Two-factor sign-in reset',
  sessions_ended: 'Logged out elsewhere',
};

export const AUDIT_OUTCOME_LABELS: Record<AuditEvent['outcome'], string> = {
  ok: 'OK',
  refused: 'Refused',
  error: 'Error',
};

export const auditActionLabel = (event: AuditEvent) => AUDIT_ACTION_LABELS[event.action] ?? event.action;

export const auditSourceLabel = (event: AuditEvent) => AUDIT_SOURCE_LABELS[event.source] ?? event.source;

/** What it was done to: an account (by email when known), or the API route with its values filled in. */
export function auditTargetLabel(event: AuditEvent, emailOf: (userId: string) => string | undefined): string {
  if (event.target === 'user') {
    const userId = event.target_params.user_id;
    return userId === undefined ? 'account' : `account ${emailOf(userId) ?? `#${userId}`}`;
  }
  return event.target
    .replace(/\{(\w+)\}/g, (placeholder, name: string) => event.target_params[name] ?? placeholder)
    .replace(/^\/api(?=\/)/, '');
}

/** Who did it: the account's email when known, else the token subject; "—" when nobody was logged in. */
export function auditActorLabel(event: AuditEvent, emailOf: (userId: string) => string | undefined): string {
  if (event.actor === null) return '—';
  return emailOf(event.actor) ?? event.actor;
}
