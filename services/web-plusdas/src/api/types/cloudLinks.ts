import type { components } from '@contracts/backend-ot';

type Schemas = components['schemas'];

// Wire types: generated from backend-ot's contract, never hand-written.
export type CloudLink = Schemas['CloudLinkResponse'];
export type CloudLinkRequest = Schemas['CloudLinkUpsertRequest'];
export type CloudLinkType = CloudLink['link_type'];
