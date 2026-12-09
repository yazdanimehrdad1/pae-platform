import type { CloudLink, CloudLinkRequest } from './types/cloudLinks';
import { ApiError, client } from './client';

// A cloud-mode site's link: where backend-ot's poller reaches the site's aggregator. Set up apart
// from the site form; a site without one uses the default aggregator.
export const cloudLinksApi = {
  /** The site's link, or null when it has none (backend-ot answers 404: the default aggregator). */
  get: async (siteId: number): Promise<CloudLink | null> => {
    try {
      return await client.get<CloudLink>(`/cloud-links/site/${siteId}`);
    } catch (error: unknown) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  },

  put: (siteId: number, payload: CloudLinkRequest): Promise<CloudLink> =>
    client.put(`/cloud-links/site/${siteId}`, payload),

  remove: (siteId: number): Promise<CloudLink> => client.deleteJson<CloudLink>(`/cloud-links/site/${siteId}`),
};
