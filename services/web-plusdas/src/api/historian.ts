import type {
  BackendPointReadings, DevicePointReadingsRequest, HeatmapReadings, HeatmapRequest, HistogramReadings, HistogramRequest,
  HistorianExportRequest, LatestPointReadings,
} from './types/historian';
import { client, type DownloadedFile } from './client';

export const historianApi = {
  getDevicePointReadings: (req: DevicePointReadingsRequest): Promise<BackendPointReadings> => {
    const params = new URLSearchParams({ point_ids: req.pointIds.join(',') });
    if (req.maxPoints !== undefined) params.set('max_points', String(req.maxPoints));
    if (req.limit !== undefined) params.set('limit', String(req.limit));
    if ('timeRange' in req) {
      params.set('time_range', req.timeRange);
    } else {
      params.set('start_time', req.startTime);
      params.set('end_time', req.endTime);
    }
    return client.get(
      `/device-point-readings/timeseries/site/${req.siteId}/device/${req.deviceId}?${params}`
    );
  },

  /** The newest `limit` readings of every point of a device (virtual points computed), newest first. */
  getRecentReadings: (siteId: string, deviceId: string, limit: number): Promise<BackendPointReadings> =>
    client.get(`/device-point-readings/timeseries/site/${siteId}/device/${deviceId}?${new URLSearchParams({ limit: String(limit) })}`),

  /** The newest stored reading of each of a device's points. */
  getLatestReadings: (siteId: string, deviceId: string): Promise<LatestPointReadings> =>
    client.get(`/device-point-readings/site/${siteId}/device/${deviceId}/latest`),

  /** One measured point's hourly averages by local day and hour (hours without readings left out),
   * from every stored reading. 404: not on the site; 400: a status point or one computed on read. */
  getHeatmap: (req: HeatmapRequest): Promise<HeatmapReadings> => {
    const params = new URLSearchParams({ point_id: String(req.pointId), time_range: req.timeRange });
    if (req.tz) params.set('tz', req.tz);
    return client.get(`/device-point-readings/heatmap/site/${req.siteId}?${params}`);
  },

  /** Measured points' readings counted per bucket (all points share the buckets), from every stored
   * reading; min/max default to the lowest/highest reading. Same errors as getHeatmap. */
  getHistogram: (req: HistogramRequest): Promise<HistogramReadings> => {
    const params = new URLSearchParams({ point_ids: req.pointIds.join(','), time_range: req.timeRange });
    if (req.bins !== undefined) params.set('bins', String(req.bins));
    if (req.min != null) params.set('min', String(req.min));
    if (req.max != null) params.set('max', String(req.max));
    return client.get(`/device-point-readings/histogram/site/${req.siteId}?${params}`);
  },

  /** Every stored reading of the trends' points over the window: one trend's CSV, or a zip of one CSV
   * per trend. 404: a point not on the site; 400: too many readings (a shorter window or fewer points). */
  exportTrends: (siteId: string, req: HistorianExportRequest): Promise<DownloadedFile> =>
    client.postForFile(`/historian-exports/site/${siteId}`, req),
};
