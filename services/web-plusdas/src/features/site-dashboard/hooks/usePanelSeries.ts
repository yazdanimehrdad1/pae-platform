import { useMemo } from 'react';
import { keepPreviousData, useQueries, useQuery } from '@tanstack/react-query';
import { forecastApi, toForecastSeries } from '@/api/forecast';
import { historianApi } from '@/api/historian';
import { loadForecastApi, toLoadForecastSeries } from '@/api/loadForecast';
import { siteFunctionsApi } from '@/api/siteFunctions';
import type { DashboardTarget } from '@/api/types/siteDashboards';
import { dashboardQueryKey, useDashboardView } from '../context';
import { forecastWindow, toSamples } from '../lib/series';
import { targetSelectionId, type Sample } from '../lib/targets';

// Plot values per series: about a panel's width in pixels (backend-ot returns every reading for a
// window up to 24 hours, and first/last/min/max per slice beyond; its bounds are 100..5000).
const MAX_POINTS = 1000;

// "Not found" from intelli-gateway: no forecast stored for that window yet, i.e. no data.
function isNoForecast(error: unknown): boolean {
  const detail = (error as { detail?: unknown } | null)?.detail;
  return typeof detail === 'string' && (detail.startsWith('no forecast') || detail.startsWith('no load forecast'));
}

export interface PanelSeries {
  /** Samples by the target's selection id, oldest first. */
  samples: Map<string, Sample[]>;
  isLoading: boolean;
  isFetching: boolean;
  isError: boolean;
}

/** The readings of a panel's targets over the dashboard's time range, refreshed with the
 * dashboard: one request per device for points (bits of one point share it), one per site
 * function, and one each for the PV and load forecasts. */
export function usePanelSeries(targets: DashboardTarget[]): PanelSeries {
  const { siteId, range, refetchInterval, devices } = useDashboardView();
  const baseKey = dashboardQueryKey(siteId);
  const refresh = { refetchInterval, refetchOnWindowFocus: false, placeholderData: keepPreviousData } as const;

  const deviceOfPoint = useMemo(() => {
    const byPoint = new Map<number, number>();
    devices.forEach(device => device.points.forEach(point => byPoint.set(point.id, device.deviceId)));
    return byPoint;
  }, [devices]);

  const pointGroups = useMemo(() => {
    const byDevice = new Map<number, number[]>();
    for (const target of targets) {
      if (target.kind !== 'point') continue;
      const deviceId = deviceOfPoint.get(target.point_id);
      if (deviceId === undefined) continue;
      const points = byDevice.get(deviceId) ?? [];
      if (!points.includes(target.point_id)) byDevice.set(deviceId, [...points, target.point_id]);
    }
    return [...byDevice.entries()].map(([deviceId, pointIds]) => ({ deviceId, pointIds: pointIds.sort((a, b) => a - b) }));
  }, [targets, deviceOfPoint]);

  const functionTargets = useMemo(() => {
    const unique = new Map<string, { name: string; deviceId?: string }>();
    for (const target of targets) {
      if (target.kind !== 'site_function') continue;
      const deviceId = target.device_id == null ? undefined : String(target.device_id);
      unique.set(`${deviceId ?? ''}:${target.function}`, { name: target.function, deviceId });
    }
    return [...unique.values()];
  }, [targets]);

  const pvIds = targets.filter(target => target.kind === 'pv_forecast').map(targetSelectionId);
  const loadIds = targets.filter(target => target.kind === 'load_forecast').map(targetSelectionId);

  const pointResults = useQueries({
    queries: pointGroups.map(({ deviceId, pointIds }) => ({
      queryKey: [...baseKey, 'points', deviceId, pointIds.join(','), range],
      queryFn: () => historianApi.getDevicePointReadings({
        siteId, deviceId: String(deviceId), pointIds: pointIds.map(String), timeRange: range, maxPoints: MAX_POINTS,
      }),
      ...refresh,
    })),
  });

  const functionResults = useQueries({
    queries: functionTargets.map(({ name, deviceId }) => ({
      queryKey: [...baseKey, 'function', deviceId ?? null, name, range],
      queryFn: () => siteFunctionsApi.getSeries({ siteId, name, deviceId, timeRange: range, maxPoints: MAX_POINTS }),
      ...refresh,
    })),
  });

  const pvResult = useQuery({
    queryKey: [...baseKey, 'pv-forecast', range],
    queryFn: async () => {
      const { start, end } = forecastWindow(range, Date.now());
      try {
        return await forecastApi.getSeries(siteId, start, end);
      } catch (error) {
        if (isNoForecast(error)) return null;
        throw error;
      }
    },
    enabled: pvIds.length > 0,
    ...refresh,
  });

  const loadResult = useQuery({
    queryKey: [...baseKey, 'load-forecast', range],
    queryFn: async () => {
      const { start, end } = forecastWindow(range, Date.now());
      try {
        return await loadForecastApi.getSeries(siteId, start, end);
      } catch (error) {
        if (isNoForecast(error)) return null;
        throw error;
      }
    },
    enabled: loadIds.length > 0,
    ...refresh,
  });

  const results = [
    ...pointResults, ...functionResults,
    ...(pvIds.length > 0 ? [pvResult] : []), ...(loadIds.length > 0 ? [loadResult] : []),
  ];
  const dataVersion = results.map(result => result.dataUpdatedAt).join(',');

  const samples = useMemo(() => {
    const byId = new Map<string, Sample[]>();
    const pvSeries = pvResult.data ? toForecastSeries(pvResult.data, pvIds) : {};
    const loadSeries = loadResult.data ? toLoadForecastSeries(loadResult.data, loadIds) : {};
    for (const target of targets) {
      const selectionId = targetSelectionId(target);
      switch (target.kind) {
        case 'point': {
          const groupIndex = pointGroups.findIndex(group => group.pointIds.includes(target.point_id));
          const readings = pointResults[groupIndex]?.data?.readings;
          byId.set(selectionId, toSamples(readings?.[String(target.point_id)], target.bit));
          break;
        }
        case 'site_function': {
          const deviceId = target.device_id == null ? undefined : String(target.device_id);
          const index = functionTargets.findIndex(fn => fn.name === target.function && fn.deviceId === deviceId);
          byId.set(selectionId, toSamples(functionResults[index]?.data?.[target.series_index ?? 0]));
          break;
        }
        case 'pv_forecast':
          byId.set(selectionId, toSamples(pvSeries[selectionId]));
          break;
        case 'load_forecast':
          byId.set(selectionId, toSamples(loadSeries[selectionId]));
          break;
      }
    }
    return byId;
    // Keyed on dataVersion: the query result arrays are new objects on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataVersion, targets, pointGroups, functionTargets]);

  return {
    samples,
    isLoading: results.some(result => result.isLoading),
    isFetching: results.some(result => result.isFetching),
    isError: results.some(result => result.isError),
  };
}
