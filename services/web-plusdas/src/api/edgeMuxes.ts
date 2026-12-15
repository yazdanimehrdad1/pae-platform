import type { EdgeMux, EdgeMuxSettings, EdgeMuxToken, EdgePollPlan } from './types/edgeMuxes';
import { ApiError, client } from './client';

// The edge mux (a box on site) paired with an edge-mode site. Set up apart from the site
// form. The box's token comes back only from pair and replaceToken, once.
export const edgeMuxesApi = {
  /** The site's box, or null when none is paired (backend-ot answers 404). */
  get: async (siteId: number): Promise<EdgeMux | null> => {
    try {
      return await client.get<EdgeMux>(`/edge-muxes/site/${siteId}`);
    } catch (error: unknown) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  },

  /** The devices and points the site's box reads now (its poll plan). */
  pollPlan: (siteId: number): Promise<EdgePollPlan> => client.get<EdgePollPlan>(`/edge-muxes/site/${siteId}/poll-plan`),

  pair: (siteId: number, settings: EdgeMuxSettings): Promise<EdgeMuxToken> =>
    client.post(`/edge-muxes/site/${siteId}`, settings),

  update: (siteId: number, settings: EdgeMuxSettings): Promise<EdgeMux> =>
    client.put(`/edge-muxes/site/${siteId}`, settings),

  replaceToken: (siteId: number): Promise<EdgeMuxToken> =>
    client.post(`/edge-muxes/site/${siteId}/token`, {}),

  unpair: (siteId: number): Promise<EdgeMux> => client.deleteJson<EdgeMux>(`/edge-muxes/site/${siteId}`),
};
