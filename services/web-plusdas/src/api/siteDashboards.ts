import type {
  PanelTypeSpec,
  SiteDashboardCreateRequest,
  SiteDashboardRankingRequest,
  SiteDashboardOrderRequest,
  SiteDashboardRecord,
  SiteDashboardUpdateRequest,
} from './types/siteDashboards';
import { client, request } from './client';

// A site's dashboards (the site page): what each shows and where is built in the UI; backend-ot
// stores them and checks every point, device and site function they name is on the site.
export const siteDashboardsApi = {
  /** Every panel type in the order to offer them, with what its targets may be and its limits. */
  panelTypes: (): Promise<PanelTypeSpec[]> => client.get('/site-dashboards/panel-types'),

  /** In their order, each with `problems`: what no longer fits the site (e.g. a deleted point). */
  list: (siteId: string): Promise<SiteDashboardRecord[]> =>
    client.get(`/site-dashboards/site/${siteId}`),

  /** Added after the others. 400 (with `errors`) when the definition doesn't fit the site, 409 on a
   * name the site already has. */
  create: (siteId: string, payload: SiteDashboardCreateRequest): Promise<SiteDashboardRecord> =>
    client.post(`/site-dashboards/site/${siteId}`, payload),

  /** `version` is the version the edit was made on: 409 (with `current_version`) when someone else
   * saved in between. Every save bumps it. */
  update: (siteId: string, dashboardId: number, payload: SiteDashboardUpdateRequest): Promise<SiteDashboardRecord> =>
    client.put(`/site-dashboards/site/${siteId}/${dashboardId}`, payload),

  /** Every dashboard of the site, in the new order. */
  reorder: (siteId: string, payload: SiteDashboardOrderRequest): Promise<SiteDashboardRecord[]> =>
    client.put(`/site-dashboards/site/${siteId}/order`, payload),

  /** The dashboards the Sites page shows (at most 5), best first: they get ranks 1, 2, ...; the
   * site's others lose theirs. Returns every dashboard of the site, in tab order; versions are
   * unchanged. */
  rank: (siteId: string, payload: SiteDashboardRankingRequest): Promise<SiteDashboardRecord[]> =>
    client.put(`/site-dashboards/site/${siteId}/ranking`, payload),

  /** Returns it as it was. */
  remove: (siteId: string, dashboardId: number): Promise<SiteDashboardRecord> =>
    request<SiteDashboardRecord>(`/site-dashboards/site/${siteId}/${dashboardId}`, { method: 'DELETE' }),
};
