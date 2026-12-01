import type { PointTimeseries, TimeseriesPoint } from './types/historian';
import type {
  LoadForecastResponse,
  LoadSourceRequest,
  LoadSourceResponse,
} from './types/loadForecast';
import { intelliGatewayClient } from './client';
import { parseLoadForecastSelectionId } from '@/shared/lib/discretePoints';

export const loadForecastApi = {
  /** The as-forecast site load over [start, end) (intelli-gateway). `end` may be in the future. */
  getSeries: (siteId: string, start: string, end: string): Promise<LoadForecastResponse> => {
    const params = new URLSearchParams({ start, end });
    return intelliGatewayClient.get(`/v1/sites/${siteId}/load-forecast/series?${params}`);
  },

  /** The point the site's load forecast is built from; 404 when none is chosen. */
  getSource: (siteId: string): Promise<LoadSourceResponse> =>
    intelliGatewayClient.get(`/v1/sites/${siteId}/load-forecast/source`),

  /** Choose the source point (admin); the gateway forecasts the site right away. */
  setSource: (siteId: string, body: LoadSourceRequest): Promise<LoadSourceResponse> =>
    intelliGatewayClient.put(`/v1/sites/${siteId}/load-forecast/source`, body),

  /** Stop forecasting the site's load (admin). */
  deleteSource: (siteId: string): Promise<void> =>
    intelliGatewayClient.delete(`/v1/sites/${siteId}/load-forecast/source`),
};

/** The load forecast as backend-ot-shaped point series for the given selections, like
 * toForecastSeries: a sample per interval_start plus a closing one at the last interval_end. */
export function toLoadForecastSeries(
  response: LoadForecastResponse,
  selectionIds: string[],
  labels: Record<string, string> = {},
): Record<string, PointTimeseries> {
  const result: Record<string, PointTimeseries> = {};
  for (const selectionId of selectionIds) {
    const selection = parseLoadForecastSelectionId(selectionId);
    if (!selection) continue;
    const samples: TimeseriesPoint[] = response.intervals.map(interval => ({
      time: interval.interval_start,
      value: interval.load_kw,
    }));
    const last = response.intervals.at(-1);
    if (last) samples.push({ time: last.interval_end, value: last.load_kw });
    result[selectionId] = {
      id: 0,
      name: labels[selectionId] ?? selectionId,
      data_type: 'float32',
      unit: response.units?.[selection.variable] ?? null,
      count: samples.length,
      timeseries: samples,
    };
  }
  return result;
}
