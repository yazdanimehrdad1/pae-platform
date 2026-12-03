// Each user's own order of the Sites page, saved as a list of site ids (the `sites.order`
// preference). Sites in the list come first, in its order; sites not in it (new ones) follow in
// the order backend-ot sends them (newest first). Ids of sites that are gone are skipped.

export type SiteMove = "up" | "down" | "top";

export function orderSites<T extends { id: string }>(sites: T[], savedIds: string[]): T[] {
  const byId = new Map(sites.map(site => [site.id, site]));
  const saved = [...new Set(savedIds)].flatMap(id => byId.get(id) ?? []);
  const savedSet = new Set(saved.map(site => site.id));
  return [...saved, ...sites.filter(site => !savedSet.has(site.id))];
}

/** The order after moving one site, as the full list of ids (so a first move also keeps every
 * other site where it shows now). Unchanged at the ends and for an id not in the list. */
export function movedOrder(orderedIds: string[], siteId: string, move: SiteMove): string[] {
  const index = orderedIds.indexOf(siteId);
  if (index < 0) return orderedIds;
  const target = move === "top" ? 0 : move === "up" ? index - 1 : index + 1;
  if (target < 0 || target >= orderedIds.length || target === index) return orderedIds;
  const without = orderedIds.filter(id => id !== siteId);
  return [...without.slice(0, target), siteId, ...without.slice(target)];
}

export const isSiteIdList = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every(item => typeof item === "string");
