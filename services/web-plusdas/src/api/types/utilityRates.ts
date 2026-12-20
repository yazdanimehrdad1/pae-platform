// Wire types of intelli-gateway's utility rates (URDB electricity tariffs), aliased from its contract.
import type { components } from '@contracts/intelli-gateway';

type Schemas = components['schemas'];

export type UtilityRateSummary = Schemas['UtilityRateSummary'];
export type UtilityRate = Schemas['UtilityRate'];
export type UtilityRateSearch = Schemas['UtilityRateSearch'];
export type UtilityRateStatus = Schemas['UtilityRateStatus'];
export type UtilitySector = NonNullable<UtilityRateSearchParams['sector']>;

export interface UtilityRateSearchParams {
  location?: string;
  utility?: string;
  sector?: 'Commercial' | 'Industrial' | 'Residential' | 'Lighting';
  radiusMiles?: number;
}
