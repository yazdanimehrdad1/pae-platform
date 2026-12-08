import type { SiteDashboardRecord } from '@/api/types/siteDashboards';

/** How many of a site's dashboards the Sites page shows (ranks 1 to this). */
export const MAX_RANK = 5;

/** The site's ranked dashboards, rank 1 first: what an expanded site card steps through. */
export function rankedDashboards(dashboards: SiteDashboardRecord[]): SiteDashboardRecord[] {
  return dashboards
    .filter(dashboard => dashboard.rank != null)
    .sort((first, second) => (first.rank ?? 0) - (second.rank ?? 0));
}

/** The ranks a dashboard can be given: the ones taken (it swaps with their holder), plus the next
 * free one while fewer than MAX_RANK are ranked and it isn't ranked yet. */
export function rankChoices(dashboards: SiteDashboardRecord[], dashboardId: number): number[] {
  const ranked = rankedDashboards(dashboards);
  const isRanked = ranked.some(dashboard => dashboard.id === dashboardId);
  const count = isRanked || ranked.length >= MAX_RANK ? ranked.length : ranked.length + 1;
  return Array.from({ length: count }, (_, index) => index + 1);
}

/** The ranking (dashboard ids, rank 1 first) after giving `dashboardId` rank `rank` (null: no
 * rank). The dashboard holding that rank takes the moved one's old place, or loses its rank when
 * the moved one had none. Gaps (a ranked dashboard deleted) close up. */
export function rankingWith(dashboards: SiteDashboardRecord[], dashboardId: number, rank: number | null): number[] {
  const ranking = rankedDashboards(dashboards).map(dashboard => dashboard.id);
  const currentIndex = ranking.indexOf(dashboardId);
  if (rank === null) return ranking.filter(id => id !== dashboardId);
  const targetIndex = Math.min(Math.max(rank, 1), MAX_RANK) - 1;
  if (targetIndex >= ranking.length) {
    return currentIndex >= 0 ? ranking : [...ranking, dashboardId];
  }
  const next = [...ranking];
  const holder = next[targetIndex];
  next[targetIndex] = dashboardId;
  if (currentIndex >= 0) next[currentIndex] = holder;
  return next;
}
