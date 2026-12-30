import type {
  UtilityRate,
  UtilityRateSearch,
  UtilityRateSearchParams,
  UtilityRateStatus,
} from './types/utilityRates';
import { intelliGatewayClient } from './client';

// intelli-gateway's utility rates: electricity tariffs from OpenEI's Utility Rate Database. The
// gateway stores nothing; the Sizing page hands a chosen rate to the optimizer (optimizerApi).
export const utilityRatesApi = {
  /** Rates in effect now near a ZIP code / address, or of one utility (exactly one of the two). */
  search: ({ location, utility, sector = 'Commercial', radiusMiles }: UtilityRateSearchParams): Promise<UtilityRateSearch> => {
    const params = new URLSearchParams({ sector });
    if (location) params.set('location', location);
    if (utility) params.set('utility', utility);
    if (radiusMiles !== undefined) params.set('radius_miles', String(radiusMiles));
    return intelliGatewayClient.get(`/v1/utility-rates?${params}`);
  },

  /** One rate with every charge, ready to import into the optimizer as is. */
  get: (label: string): Promise<UtilityRate> =>
    intelliGatewayClient.get(`/v1/utility-rates/${encodeURIComponent(label)}`),

  /** Whether a rate is still current: ended, superseded by newer rates, or edited. */
  status: (label: string): Promise<UtilityRateStatus> =>
    intelliGatewayClient.get(`/v1/utility-rates/${encodeURIComponent(label)}/status`),
};
