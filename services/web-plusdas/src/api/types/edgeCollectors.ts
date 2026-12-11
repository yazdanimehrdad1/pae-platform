import type { components } from '@contracts/backend-ot';

type Schemas = components['schemas'];

// Wire types: generated from backend-ot's contract, never hand-written.
export type EdgeCollector = Schemas['EdgeCollectorResponse'];
export type EdgeCollectorSettings = Schemas['EdgeCollectorSettings'];
export type EdgeCollectorToken = Schemas['EdgeCollectorTokenResponse'];
export type EdgeDeviceHealth = Schemas['EdgeDeviceHealth'];
export type EdgeDeviceReadState = EdgeDeviceHealth['state'];
export type EdgePollPlan = Schemas['EdgePollPlan'];
export type EdgePollDevice = Schemas['EdgePollDevice'];
