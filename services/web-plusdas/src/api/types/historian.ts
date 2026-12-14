import type { components, paths } from '@contracts/backend-ot';

// Wire types: generated from backend-ot's contract, never hand-written.
type TimeseriesQuery = NonNullable<
  paths['/api/device-point-readings/timeseries/site/{site_id}/device/{device_id}']['get']['parameters']['query']
>;
export type TimeRange = NonNullable<TimeseriesQuery['time_range']>;
export type BackendPointReadings = components['schemas']['TimeseriesResponse'];
export type LatestPointReadings = components['schemas']['LatestResponse'];
export type PointTimeseries = components['schemas']['PointTimeseries'];
export type TimeseriesPoint = components['schemas']['TimeseriesPoint'];
// A Historian export: the window and the trends, one CSV each (several come zipped).
export type HistorianExportRequest = components['schemas']['HistorianExportRequest'];

// Arguments of historianApi.getDevicePointReadings (a client call signature, not a wire type).
interface DevicePointReadingsBase {
  siteId: string;
  deviceId: string;
  pointIds: string[];
  // A chart's request: every reading up to 24 hours, plot values beyond, with gap markers (no value).
  maxPoints?: number;
  // Without maxPoints: at most this many readings per point, the newest (backend-ot's default 1000).
  limit?: number;
}
export type DevicePointReadingsRequest =
  | (DevicePointReadingsBase & { timeRange: TimeRange })
  | (DevicePointReadingsBase & { startTime: string; endTime: string });

// Aggregates of measured points' stored readings over a window (every reading, not plot values).
export type HeatmapReadings = components['schemas']['HeatmapResponse'];
export type HeatmapCell = components['schemas']['HeatmapCell'];
export type HistogramReadings = components['schemas']['HistogramResponse'];
export type HistogramPointCounts = components['schemas']['HistogramPointCounts'];
type HeatmapQuery = NonNullable<paths['/api/device-point-readings/heatmap/site/{site_id}']['get']['parameters']['query']>;
type HistogramQuery = NonNullable<paths['/api/device-point-readings/histogram/site/{site_id}']['get']['parameters']['query']>;

// Arguments of historianApi.getHeatmap / getHistogram (client call signatures, not wire types).
export interface HeatmapRequest {
  siteId: string;
  pointId: number;
  timeRange: NonNullable<HeatmapQuery['time_range']>;
  /** IANA zone the days and hours are in; default: the site's. */
  tz?: string;
}
export interface HistogramRequest {
  siteId: string;
  pointIds: number[];
  timeRange: NonNullable<HistogramQuery['time_range']>;
  bins?: number;
  min?: number | null;
  max?: number | null;
}
