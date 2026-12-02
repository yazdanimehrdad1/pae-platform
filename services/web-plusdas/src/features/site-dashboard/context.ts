import { createContext, useContext } from 'react';
import type { TimeRange } from '@/api/types/historian';
import type { DevicePointsEntry } from '@/api/types/devices';

// What every panel of the open dashboard shares: the site, the time range and refresh the page
// shows now (the dashboard's defaults until the viewer changes them), the zone times are shown in,
// and the site's devices and points.
export interface DashboardView {
  siteId: string;
  range: TimeRange;
  /** Reload every this many ms; false: only on request. */
  refetchInterval: number | false;
  timeZone: string;
  devices: DevicePointsEntry[];
  /** The site's devices and points with the deleted ones, when the dashboard has problems: only
   * to name what a panel still shows after it was deleted. */
  formerDevices?: DevicePointsEntry[];
}

export const DashboardViewContext = createContext<DashboardView | null>(null);

export function useDashboardView(): DashboardView {
  const view = useContext(DashboardViewContext);
  if (!view) throw new Error('useDashboardView is used outside a dashboard');
  return view;
}

/** Every query of a site's dashboards starts with this key: what Refresh refetches. */
export const dashboardQueryKey = (siteId: string) => ['site-dashboard-data', siteId] as const;
