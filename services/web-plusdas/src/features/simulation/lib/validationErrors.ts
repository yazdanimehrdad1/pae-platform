import { getErrorMessage } from '@/api/client';

// powerflow's 422 answers, turned into messages per field of the site editor. FastAPI lists each
// problem with a `loc` (["body", "bess", 0, "inverter", "s_rated_kva"]); a problem with the whole
// site (a site-wide check, like an unknown collector) has a short loc (["body"]) and is shown at
// the top only. Any other error (409, network) is one message.

export interface SiteFieldErrors {
  // pathKey (e.g. "bess.0.inverter.s_rated_kva") → its messages
  byPath: Map<string, string[]>;
  // Every problem in words, with its field when it has one: for the summary at the top.
  messages: string[];
}

export const NO_FIELD_ERRORS: SiteFieldErrors = { byPath: new Map(), messages: [] };

interface ValidationItem {
  loc?: unknown;
  msg?: unknown;
}

// Pydantic prefixes model-validator messages with "Value error, ".
const cleanMessage = (message: string) => message.replace(/^Value error, /, '');

export function siteFieldErrors(error: unknown): SiteFieldErrors {
  const detail = error && typeof error === 'object' && 'detail' in error ? (error as { detail: unknown }).detail : undefined;
  if (!Array.isArray(detail)) return { byPath: new Map(), messages: [getErrorMessage(error, 'Saving the site failed')] };
  const byPath = new Map<string, string[]>();
  const messages: string[] = [];
  for (const item of detail as ValidationItem[]) {
    const message = cleanMessage(String(item?.msg ?? 'Invalid value'));
    const loc = Array.isArray(item?.loc) ? (item.loc as unknown[]) : [];
    const path = (loc[0] === 'body' ? loc.slice(1) : loc).map(String);
    if (path.length === 0) {
      messages.push(message);
      continue;
    }
    const key = path.join('.');
    byPath.set(key, [...(byPath.get(key) ?? []), message]);
    messages.push(`${key}: ${message}`);
  }
  return { byPath, messages };
}
