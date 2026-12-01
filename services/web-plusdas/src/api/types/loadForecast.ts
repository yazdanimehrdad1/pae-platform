import type { components } from '@contracts/intelli-gateway';

type Schemas = components['schemas'];

// Wire types: generated from intelli-gateway's contract, never hand-written.
export type LoadForecastResponse = Schemas['LoadForecastResponse'];
export type LoadForecastInterval = Schemas['LoadForecastIntervalResponse'];
export type LoadSourceRequest = Schemas['LoadSourceRequest'];
export type LoadSourceResponse = Schemas['LoadSourceResponse'];

// The load forecast series the Historian offers (site total only). Key = the contract's field.
export type LoadForecastVariable = keyof Pick<LoadForecastInterval, 'load_kw'>;

export const LOAD_FORECAST_VARIABLES: Record<LoadForecastVariable, string> = {
  load_kw: 'Site load',
};
