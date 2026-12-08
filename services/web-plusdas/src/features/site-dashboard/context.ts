import { createContext, useContext, useMemo } from 'react';
import type { TimeRange } from '@/api/types/historian';
import type { DevicePointsEntry } from '@/api/types/devices';
import type { DashboardTime, RefreshSeconds } from '@/api/types/siteDashboards';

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

/** A dashboard's time range and refresh when its definition sets none. */
export const DEFAULT_VIEW_RANGE: TimeRange = '1D';
export const DEFAULT_REFRESH_SECONDS: RefreshSeconds = 60;

/** The range and refresh a dashboard shows: the viewer's choice, else the dashboard's, else the defaults. */
export function viewTime(
  time: DashboardTime | null | undefined,
  chosen: { range?: TimeRange | null; refreshSeconds?: RefreshSeconds | null } = {},
): { range: TimeRange; refreshSeconds: RefreshSeconds } {
  return {
    range: chosen.range ?? time?.range ?? DEFAULT_VIEW_RANGE,
    refreshSeconds: chosen.refreshSeconds ?? time?.refresh_seconds ?? DEFAULT_REFRESH_SECONDS,
  };
}

/** The view a page gives its panels (DashboardViewContext), kept stable while nothing changes. */
export function useDashboardViewValue(
  { siteId, range, refreshSeconds, timeZone, devices, formerDevices }:
    Omit<DashboardView, 'refetchInterval'> & { refreshSeconds: number },
): DashboardView {
  return useMemo(() => ({
    siteId, range, timeZone, devices, formerDevices, refetchInterval: refreshSeconds > 0 ? refreshSeconds * 1000 : false,
  }), [siteId, range, timeZone, devices, formerDevices, refreshSeconds]);
}

export const DashboardViewContext = createContext<DashboardView | null>(null);

export function useDashboardView(): DashboardView {
  const view = useContext(DashboardViewContext);
  if (!view) throw new Error('useDashboardView is used outside a dashboard');
  return view;
}

/** Every query of a site's dashboards starts with this key: what Refresh refetches. */
export const dashboardQueryKey = (siteId: string) => ['site-dashboard-data', siteId] as const;
