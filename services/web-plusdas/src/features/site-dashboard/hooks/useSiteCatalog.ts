import { useQuery } from '@tanstack/react-query';
import { devicesApi } from '@/api/devices';
import type { DevicePointsEntry } from '@/api/types/devices';

// One empty list, so a dashboard without problems keeps the same value between renders.
const NO_DEVICES: DevicePointsEntry[] = [];

export interface SiteCatalog {
  /** The site's devices and their points. */
  devices: DevicePointsEntry[];
  /** The same with soft-deleted devices and points, loaded only with `withDeleted`: names what a
   * panel still shows after it was deleted. Empty otherwise. */
  formerDevices: DevicePointsEntry[];
  isLoading: boolean;
}

// The site's devices and their points: names and units for the panels, devices for the point
// lookups. The same query (and cache) as the asset tree's. `withDeleted` (the dashboard has
// problems) also reads the deleted ones, so a panel can name a deleted point instead of its id.
export function useSiteCatalog(siteId: string, { withDeleted = false }: { withDeleted?: boolean } = {}): SiteCatalog {
  const { data: devices = NO_DEVICES, isLoading } = useQuery({
    queryKey: ['site-devices-with-points', siteId],
    queryFn: () => devicesApi.getBySiteWithPoints(siteId),
    enabled: !!siteId,
  });
  const { data: formerDevices = NO_DEVICES } = useQuery({
    queryKey: ['site-devices-with-points', siteId, 'including-deleted'],
    queryFn: () => devicesApi.getBySiteWithPointsIncludingDeleted(siteId),
    enabled: !!siteId && withDeleted,
  });
  return { devices, formerDevices: withDeleted ? formerDevices : NO_DEVICES, isLoading };
}
