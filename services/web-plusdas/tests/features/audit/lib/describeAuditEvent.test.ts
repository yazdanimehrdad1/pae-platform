import { describe, expect, it } from 'vitest';
import type { AuditEvent } from '@/api/types/auditEvents';
import { auditActionLabel, auditActorLabel, auditSourceLabel, auditTargetLabel } from '@/features/audit/lib/describeAuditEvent';

const base: AuditEvent = {
  id: 1,
  occurred_at: '2026-12-15T10:00:00Z',
  source: 'backend-ot',
  actor: '1',
  actor_roles: ['super_admin'],
  action: 'delete',
  target: '/api/devices/site/{site_id}/devices/{device_id}',
  target_params: { site_id: '3', device_id: '12' },
  site_id: 3,
  outcome: 'ok',
  detail: 'HTTP 204',
  client_ip: '10.0.0.1',
};
const emails: Record<string, string> = { '1': 'admin@plusdas.local', '2': 'demo@plusdas.local' };
const emailOf = (userId: string) => emails[userId];

describe('describeAuditEvent', () => {
  it('fills a route template with its values and drops the /api prefix', () => {
    expect(auditTargetLabel(base, emailOf)).toBe('/devices/site/3/devices/12');
  });

  it('names a target account by email, or by id when unknown', () => {
    const account = { ...base, source: 'intelli-gateway', action: 'user_updated', target: 'user', target_params: { user_id: '2' } };
    expect(auditTargetLabel(account, emailOf)).toBe('account demo@plusdas.local');
    expect(auditTargetLabel({ ...account, target_params: { user_id: '9' } }, emailOf)).toBe('account #9');
  });

  it('labels both services\' actions, and shows an unknown action as is', () => {
    expect(auditActionLabel(base)).toBe('Deleted');
    expect(auditActionLabel({ ...base, action: 'login_failed' })).toBe('Login failed');
    expect(auditActionLabel({ ...base, action: 'something_new' })).toBe('something_new');
  });

  it('shows the actor by email, the subject when unknown, and a dash when nobody was logged in', () => {
    expect(auditActorLabel(base, emailOf)).toBe('admin@plusdas.local');
    expect(auditActorLabel({ ...base, actor: 'service-account-intelli-gateway' }, emailOf)).toBe('service-account-intelli-gateway');
    expect(auditActorLabel({ ...base, actor: null }, emailOf)).toBe('—');
  });

  it('labels the source', () => {
    expect(auditSourceLabel(base)).toBe('Site data');
    expect(auditSourceLabel({ ...base, source: 'intelli-gateway' })).toBe('Accounts & sign-in');
  });
});
