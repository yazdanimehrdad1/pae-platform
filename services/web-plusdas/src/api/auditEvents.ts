import { client, intelliGatewayClient } from './client';
import type { AuditEventsPage } from './types/auditEvents';

const auditQuery = (params: { siteId?: number; before?: number | null }) => {
  const query = new URLSearchParams();
  if (params.siteId !== undefined) query.set('site_id', String(params.siteId));
  if (params.before != null) query.set('before', String(params.before));
  const suffix = query.toString();
  return suffix ? `?${suffix}` : '';
};

// The audit logs, each newest first, in the shape every service shares (kept 30 days).
export const auditEventsApi = {
  /** backend-ot: changes to sites and their data. Super admins see every site's; admins only their
   * sites' (403 for another site); engineers none. */
  listSiteChanges: (params: { siteId?: number; before?: number | null }): Promise<AuditEventsPage> =>
    client.get(`/audit-events${auditQuery(params)}`),
  /** intelli-gateway: logins, logouts and account changes. Super admins only. */
  listAccountEvents: (params: { before?: number | null }): Promise<AuditEventsPage> =>
    intelliGatewayClient.get(`/v1/audit-events${auditQuery(params)}`),
};
