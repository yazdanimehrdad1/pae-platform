import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { siteDashboardsApi } from '@/api/siteDashboards';
import type {
  SiteDashboardCreateRequest, SiteDashboardRecord, SiteDashboardUpdateRequest,
} from '@/api/types/siteDashboards';

export const siteDashboardsKey = (siteId: string) => ['site-dashboards', siteId] as const;

/** The site's dashboards (in order) and the calls that change them; each keeps the list's cache
 * up to date with what backend-ot answered. */
export function useSiteDashboards(siteId: string) {
  const queryClient = useQueryClient();
  const key = siteDashboardsKey(siteId);

  const dashboards = useQuery({
    queryKey: key,
    queryFn: () => siteDashboardsApi.list(siteId),
    enabled: !!siteId,
  });

  const replace = (saved: SiteDashboardRecord) =>
    queryClient.setQueryData<SiteDashboardRecord[]>(key, current =>
      current?.map(dashboard => (dashboard.id === saved.id ? saved : dashboard)) ?? [saved]);

  const create = useMutation({
    mutationFn: (payload: SiteDashboardCreateRequest) => siteDashboardsApi.create(siteId, payload),
    onSuccess: created => queryClient.setQueryData<SiteDashboardRecord[]>(key, current => [...(current ?? []), created]),
  });

  const update = useMutation({
    mutationFn: ({ dashboardId, payload }: { dashboardId: number; payload: SiteDashboardUpdateRequest }) =>
      siteDashboardsApi.update(siteId, dashboardId, payload),
    onSuccess: replace,
  });

  const remove = useMutation({
    mutationFn: (dashboardId: number) => siteDashboardsApi.remove(siteId, dashboardId),
    onSuccess: deleted => queryClient.setQueryData<SiteDashboardRecord[]>(key, current =>
      current?.filter(dashboard => dashboard.id !== deleted.id) ?? []),
  });

  const reorder = useMutation({
    mutationFn: (dashboardIds: number[]) => siteDashboardsApi.reorder(siteId, { dashboard_ids: dashboardIds }),
    onSuccess: ordered => queryClient.setQueryData(key, ordered),
  });

  const rank = useMutation({
    mutationFn: (rankedIds: number[]) => siteDashboardsApi.rank(siteId, { dashboard_ids: rankedIds }),
    onSuccess: dashboards => queryClient.setQueryData(key, dashboards),
  });

  const reload = () => queryClient.invalidateQueries({ queryKey: key });

  return { dashboards, create, update, remove, reorder, rank, reload };
}

/** True for backend-ot's 409 on a save made on an outdated version. */
export function isVersionConflict(error: unknown): boolean {
  const failure = error as { status?: number; detail?: { current_version?: unknown } } | null;
  return failure?.status === 409 && typeof failure.detail?.current_version === 'number';
}
