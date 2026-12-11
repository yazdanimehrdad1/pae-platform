import type { EdgeCollector, EdgeCollectorSettings, EdgeCollectorToken, EdgePollPlan } from './types/edgeCollectors';
import { ApiError, client } from './client';

// The edge collector (a box on site) paired with an edge-mode site. Set up apart from the site
// form. The box's token comes back only from pair and replaceToken, once.
export const edgeCollectorsApi = {
  /** The site's box, or null when none is paired (backend-ot answers 404). */
  get: async (siteId: number): Promise<EdgeCollector | null> => {
    try {
      return await client.get<EdgeCollector>(`/edge-collectors/site/${siteId}`);
    } catch (error: unknown) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  },

  /** The devices and points the site's box reads now (its poll plan). */
  pollPlan: (siteId: number): Promise<EdgePollPlan> => client.get<EdgePollPlan>(`/edge-collectors/site/${siteId}/poll-plan`),

  pair: (siteId: number, settings: EdgeCollectorSettings): Promise<EdgeCollectorToken> =>
    client.post(`/edge-collectors/site/${siteId}`, settings),

  update: (siteId: number, settings: EdgeCollectorSettings): Promise<EdgeCollector> =>
    client.put(`/edge-collectors/site/${siteId}`, settings),

  replaceToken: (siteId: number): Promise<EdgeCollectorToken> =>
    client.post(`/edge-collectors/site/${siteId}/token`, {}),

  unpair: (siteId: number): Promise<EdgeCollector> => client.deleteJson<EdgeCollector>(`/edge-collectors/site/${siteId}`),
};
