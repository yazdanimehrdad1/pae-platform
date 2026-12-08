import type { TimeRange } from '@/api/types/historian';
import { MAX_FORECAST_SPAN_MS, TIME_RANGE_MS } from '@/shared/lib/timeRanges';
import type { TimeWindow } from '../types';

// How far back each preset reaches.
export const PRESET_MS: Record<TimeRange, number> = TIME_RANGE_MS;

// "Forecast ahead" choices: how far past now a preset window's forecast reaches.
export const FORECAST_AHEAD_HOURS = [0, 24, 48, 72] as const;
export type ForecastAheadHours = (typeof FORECAST_AHEAD_HOURS)[number];

/** The forecast's window for a chart: a preset reaches back from now and `aheadHours` past it;
 * a custom range (or a zoom) is used as given, and may itself end in the future. At most the
 * window's last 10 days. */
export function forecastRange(
  timeWindow: TimeWindow,
  aheadHours: number,
  now: number = Date.now(),
): { start: string; end: string } {
  const [start, end] = 'preset' in timeWindow
    ? [now - PRESET_MS[timeWindow.preset], now + aheadHours * 3_600_000]
    : [new Date(timeWindow.startTime).getTime(), new Date(timeWindow.endTime).getTime()];
  return {
    start: new Date(Math.max(start, end - MAX_FORECAST_SPAN_MS)).toISOString(),
    end: new Date(end).toISOString(),
  };
}
